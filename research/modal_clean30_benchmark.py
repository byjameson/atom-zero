"""Clean 30-task MBPP benchmark: base vs LoRA v1 vs LoRA v2."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import modal

app = modal.App("atom-zero-clean30")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install("torch", "transformers", "accelerate", "datasets",
                 "sentencepiece", "huggingface_hub", "peft")
)
models = modal.Volume.from_name("atom-zero-models", create_if_missing=True)
skills = modal.Volume.from_name("atom-zero-skills", create_if_missing=True)
BASE = ("/models/atom-zero-1.5b-base"
        if Path("/models/atom-zero-1.5b-base").exists()
        else "byjameson/atom-zero-1.5b")
CANDIDATES = [
    ("base", ""),
    ("lora_v1", "/models/atom-zero-mbpp-lora-15b"),
    ("lora_v2", "/models/atom-zero-mbpp-lora-15b-v2"),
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


def _extract_code(text: str) -> str:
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


@app.function(image=image, gpu="T4", timeout=7200,
              volumes={"/models": models, "/skills": skills})
def run() -> dict:
    import torch
    from datasets import load_dataset
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    rows = list(load_dataset("google-research-datasets/mbpp", "full")["validation"])[30:60]
    report = {}
    for label, adapter in CANDIDATES:
        if adapter and not Path(adapter).exists():
            report[label] = {"status": "missing_adapter"}
            continue
        tokenizer = AutoTokenizer.from_pretrained(BASE, trust_remote_code=True)
        model = AutoModelForCausalLM.from_pretrained(
            BASE, torch_dtype=torch.float16, device_map="cuda",
            trust_remote_code=True)
        if adapter:
            model = PeftModel.from_pretrained(model, adapter)
        model.eval()
        workdir = Path(tempfile.mkdtemp(prefix=f"clean30-{label}-"))
        out_dir = Path("/skills/clean30") / label
        out_dir.mkdir(parents=True, exist_ok=True)
        failures_path = out_dir / "failures.jsonl"
        successes_path = out_dir / "successes.jsonl"
        failures_path.write_text("", encoding="utf-8")
        successes_path.write_text("", encoding="utf-8")
        pass1 = pass2 = 0
        for row in rows:
            outcomes = []
            prompt = tokenizer.apply_chat_template(
                [{"role": "user", "content": _instruction(row)}],
                tokenize=False, add_generation_prompt=True)
            for attempt in range(2):
                inputs = tokenizer(prompt, return_tensors="pt").to("cuda")
                with torch.inference_mode():
                    generated = model.generate(
                        **inputs, max_new_tokens=256, do_sample=False,
                        pad_token_id=tokenizer.eos_token_id)
                text = tokenizer.decode(
                    generated[0][inputs["input_ids"].shape[1]:],
                    skip_special_tokens=True)
                code = _extract_code(text)
                ok, output = _run_one(code, row, workdir)
                outcomes.append(ok)
                if ok:
                    break
                prompt = tokenizer.apply_chat_template(
                    [{"role": "user", "content": _instruction(row)},
                     {"role": "assistant", "content": code},
                     {"role": "user", "content":
                      "This code failed the tests:\n" + output[-1000:]
                      + "\nFix it. Return only the complete function code."}],
                    tokenize=False, add_generation_prompt=True)
            pass1 += int(outcomes[0])
            pass2 += int(any(outcomes))
            record = {"task_id": row["task_id"], "outcomes": outcomes}
            with (successes_path if any(outcomes) else failures_path).open(
                    "a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            print(label, row["task_id"], outcomes, flush=True)
        report[label] = {
            "tasks": len(rows),
            "pass_at_1": pass1 / max(1, len(rows)),
            "pass_at_2_feedback": pass2 / max(1, len(rows)),
            "passes": [pass1, pass2],
        }
        del model
        torch.cuda.empty_cache()

    (Path("/skills") / "clean30_benchmark.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    skills.commit()
    return report


@app.local_entrypoint()
def main():
    print(json.dumps(run.remote(), indent=2))
