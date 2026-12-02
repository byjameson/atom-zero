"""Execution-verified portfolio on the held-out external MBPP split.

The six-model baseline showed Atom Zero 1.5B at 16/30 vs Qwen2.5-1.5B at
18/30. This run asks the system-level question instead: with the tests
available (the coding-loop premise), does keeping the specialist adapters and
letting the verifier pick a passing candidate beat the best single model?

Reuses base and LoRA v2 records from external_baseline.json, evaluates the
remaining Atom Zero specialists on the same 30 tasks with the same prompt and
harness, and reports pass@1/pass@2 per model plus the union and each model's
unique contribution.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import modal

app = modal.App("atom-zero-external-portfolio")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install("torch", "transformers", "accelerate", "datasets",
                 "sentencepiece", "huggingface_hub", "peft")
)
models = modal.Volume.from_name("atom-zero-models", create_if_missing=True)
skills = modal.Volume.from_name("atom-zero-skills", create_if_missing=True)
MODELS = [
    ("atomzero_1.5b", "byjameson/atom-zero-1.5b", ""),
    ("atomzero_lora_v1", "byjameson/atom-zero-1.5b",
     "/models/atom-zero-mbpp-lora-15b"),
    ("atomzero_lora_v2", "byjameson/atom-zero-1.5b",
     "/models/atom-zero-mbpp-lora-15b-v2"),
    ("atomzero_distill_v3", "byjameson/atom-zero-1.5b",
     "/models/atom-zero-distill-v3"),
    ("atomzero_v4_pilot", "byjameson/atom-zero-1.5b",
     "/models/atom-zero-selfdistill-v4"),
    ("atomzero_v4_full", "byjameson/atom-zero-1.5b",
     "/models/atom-zero-selfdistill-v4-374"),
]


def _signature(code: str) -> str:
    for line in code.splitlines():
        if line.lstrip().startswith("def "):
            return line.strip()
    return ""


def _instruction(row: dict) -> str:
    return (
        "Write a Python function for this task.\n"
        f"{row.get('text', '').strip()}\n"
        f"Signature: {_signature(row.get('code', ''))}\n"
        "Return only the complete function code in one Python code block.")


def _extract(text: str) -> str:
    match = re.search(r"```(?:python)?\s*(.*?)```", text, re.DOTALL)
    body = match.group(1) if match else text
    lines = body.splitlines()
    for index, line in enumerate(lines):
        if line.lstrip().startswith(("def ", "import ", "from ", "class ")):
            return "\n".join(lines[index:]).strip() + "\n"
    return body.strip() + "\n"


def _run_one(code: str, row: dict, workdir: Path) -> tuple[bool, str]:
    program = (code + "\n" + str(row.get("test_setup_code") or "") + "\n"
               + "\n".join(str(item) for item in row.get("test_list", [])))
    path = workdir / f"portfolio_{row['task_id']}.py"
    path.write_text(program, encoding="utf-8")
    try:
        result = subprocess.run(
            [sys.executable, str(path)], cwd=workdir, capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=10,
            env={"PATH": os.environ.get("PATH", ""),
                 "PYTHONIOENCODING": "utf-8"})
        return result.returncode == 0, (result.stdout + result.stderr)[-1000:]
    except subprocess.TimeoutExpired:
        return False, "timeout"


@app.function(image=image, gpu="A10G", timeout=7200,
              volumes={"/models": models, "/skills": skills})
def run() -> dict:
    import torch
    from datasets import load_dataset
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    rows = list(load_dataset(
        "google-research-datasets/mbpp", "full")["validation"])[30:60]
    task_ids = [int(row["task_id"]) for row in rows]
    workdir = Path(tempfile.mkdtemp(prefix="external-portfolio-"))

    report = {}
    partial_path = Path("/skills/external_portfolio.partial.json")
    if partial_path.is_file():
        try:
            report = json.loads(partial_path.read_text(encoding="utf-8"))
            print("resumed", sorted(report), flush=True)
        except Exception as exc:
            print("resume failed", exc, flush=True)

    baseline_path = Path("/skills/external_baseline.json")
    baseline = {}
    if baseline_path.is_file():
        try:
            baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        except Exception as exc:
            print("baseline read failed", exc, flush=True)

    for label, base_id, adapter in MODELS:
        if label in report and "pass_at_1" in report[label]:
            print("skip done", label, flush=True)
            continue
        if label in baseline and "pass_at_1" in baseline[label]:
            entry = baseline[label]
            got = [int(record["task_id"]) for record in entry["records"]]
            if got == task_ids:
                report[label] = dict(entry)
                report[label]["source"] = "external_baseline"
                partial_path.write_text(
                    json.dumps(report, indent=2) + "\n", encoding="utf-8")
                print("reuse", label, entry["pass_at_1"], entry["pass_at_2"],
                      flush=True)
                continue
        if adapter and not Path(adapter).exists():
            print("missing adapter", label, flush=True)
            report[label] = {"status": "missing_adapter"}
            continue

        tokenizer = AutoTokenizer.from_pretrained(base_id, trust_remote_code=True)
        model = AutoModelForCausalLM.from_pretrained(
            base_id, torch_dtype=torch.float16, device_map="cuda",
            trust_remote_code=True)
        if adapter:
            model = PeftModel.from_pretrained(model, adapter)
        model.eval()

        def prompt_for(text: str) -> str:
            messages = [{"role": "user", "content": text}]
            try:
                return tokenizer.apply_chat_template(
                    messages, tokenize=False, add_generation_prompt=True)
            except Exception:
                return text + "\n\nAnswer:\n"

        def generate(prompt: str) -> str:
            inputs = tokenizer(prompt, return_tensors="pt").to("cuda")
            with torch.inference_mode():
                output = model.generate(
                    **inputs, max_new_tokens=256, do_sample=False,
                    pad_token_id=tokenizer.eos_token_id)
            return tokenizer.decode(
                output[0][inputs["input_ids"].shape[1]:],
                skip_special_tokens=True)

        pass1 = pass2 = 0
        records = []
        for row in rows:
            outcomes = []
            prompt = prompt_for(_instruction(row))
            for attempt in range(2):
                code = _extract(generate(prompt))
                ok, output = _run_one(code, row, workdir)
                outcomes.append(ok)
                if ok:
                    break
                prompt = prompt_for(
                    _instruction(row) + "\n\nFirst attempt:\n" + code
                    + "\n\nThis code failed the tests:\n" + output
                    + "\nFix it. Return only the complete function code.")
            pass1 += int(outcomes[0])
            pass2 += int(any(outcomes))
            records.append({"task_id": row["task_id"],
                            "outcomes": outcomes})
            print(label, row["task_id"], outcomes, flush=True)
        report[label] = {"tasks": len(rows), "pass_at_1": pass1,
                         "pass_at_2": pass2, "records": records,
                         "source": "evaluated"}
        partial_path.write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8")
        skills.commit()
        print("summary", label, pass1, pass2, flush=True)
        del model
        torch.cuda.empty_cache()

    # Task-level union with execution-verified selection.
    cells = {}
    for label, entry in report.items():
        if "records" not in entry:
            continue
        for record in entry["records"]:
            tid = int(record["task_id"])
            cells.setdefault(tid, {})[label] = bool(any(record["outcomes"]))
    union = {"tasks": len(task_ids), "pass_at_2": 0}
    winners = {}
    for tid in task_ids:
        solved_by = [label for label, passed in cells.get(tid, {}).items()
                     if passed]
        if solved_by:
            union["pass_at_2"] += 1
            winners[str(tid)] = solved_by
    unique = {}
    labels_all = sorted({label for cell in cells.values() for label in cell})
    for label in labels_all:
        unique[label] = sorted(
            tid for tid in task_ids
            if cells.get(tid, {}).get(label)
            and sum(1 for other in cells.get(tid, {})
                    if other != label and cells[tid][other]) == 0)
    union["winners"] = winners
    union["unique_wins"] = unique
    report["portfolio"] = union
    (Path("/skills") / "external_portfolio.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    skills.commit()
    return {label: (entry.get("pass_at_1"), entry.get("pass_at_2"),
                    entry.get("source"))
            for label, entry in report.items() if isinstance(entry, dict)}


@app.local_entrypoint()
def main():
    print(json.dumps(run.remote(), indent=2)[:20000])
