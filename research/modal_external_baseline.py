"""External baseline on the same held-out MBPP 30 tasks.

Compares Atom Zero 1.5B, its LoRA specialist, Qwen2.5-0.5B/1.5B,
SmolLM2-360M and TinyLlama-1.1B under one prompt, one test harness and
greedy decoding + one feedback repair.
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

app = modal.App("atom-zero-external-baseline")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install("torch", "transformers", "accelerate", "datasets",
                 "sentencepiece", "huggingface_hub", "peft")
)
models = modal.Volume.from_name("atom-zero-models", create_if_missing=True)
skills = modal.Volume.from_name("atom-zero-skills", create_if_missing=True)
MODELS = [
    ("atomzero_1.5b", "byjameson/atom-zero-1.5b", ""),
    ("atomzero_lora_v2", "byjameson/atom-zero-1.5b",
     "/models/atom-zero-mbpp-lora-15b-v2"),
    ("qwen2.5_0.5b", "Qwen/Qwen2.5-0.5B-Instruct", ""),
    ("qwen2.5_1.5b", "Qwen/Qwen2.5-1.5B-Instruct", ""),
    ("smollm2_360m", "HuggingFaceTB/SmolLM2-360M-Instruct", ""),
    ("tinyllama_1.1b", "TinyLlama/TinyLlama-1.1B-Chat-v1.0", ""),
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
    path = workdir / f"test_{row['task_id']}.py"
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
def run(start: int = 30) -> dict:
    import torch
    from datasets import load_dataset
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    rows = list(load_dataset(
        "google-research-datasets/mbpp", "full")["validation"])[start:start + 30]
    task_ids = [int(row["task_id"]) for row in rows]
    stem = "external_baseline" if start == 30 else f"external_baseline_{start}"
    workdir = Path(tempfile.mkdtemp(prefix="external-"))
    report = {}
    partial_path = Path("/skills") / f"{stem}.partial.json"
    if partial_path.is_file():
        try:
            report = json.loads(partial_path.read_text(encoding="utf-8"))
            print("resumed", sorted(report), flush=True)
        except Exception as exc:
            print("resume failed", exc, flush=True)
    for label, base_id, adapter in MODELS:
        if label in report and "pass_at_1" in report[label]:
            got = sorted(int(record["task_id"])
                         for record in report[label].get("records", []))
            if got == sorted(task_ids):
                print("skip done", label, flush=True)
                continue
            print("split changed, redo", label, flush=True)
        if adapter and not Path(adapter).exists():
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
                         "pass_at_2": pass2, "records": records}
        partial_path.write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8")
        skills.commit()
        print("summary", label, pass1, pass2, flush=True)
        del model
        torch.cuda.empty_cache()

    (Path("/skills") / f"{stem}.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    skills.commit()
    return report


@app.local_entrypoint()
def main(start: int = 30):
    print(json.dumps(run.remote(start), indent=2)[:20000])
