"""Zero-shot MBPP pass@k for the 1.5B bridge tier on a Modal T4."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import modal

app = modal.App("atom-zero-mbpp-15b")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install("torch", "transformers", "accelerate", "datasets",
                 "sentencepiece", "huggingface_hub")
)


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
        return result.returncode == 0, (result.stdout + result.stderr)[-800:]
    except subprocess.TimeoutExpired:
        return False, "timeout"


@app.function(image=image, gpu="T4", timeout=5400)
def run() -> dict:
    import torch
    from datasets import load_dataset
    from transformers import AutoModelForCausalLM, AutoTokenizer

    model_name = "byjameson/atom-zero-1.5b"
    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(
        model_name, torch_dtype=torch.float16, device_map="cuda",
        trust_remote_code=True)
    model.eval()

    rows = list(load_dataset("google-research-datasets/mbpp", "full")["test"])[:30]
    workdir = Path(tempfile.mkdtemp(prefix="mbpp15-"))
    passes = [0, 0, 0]
    samples = []
    for index, row in enumerate(rows, 1):
        messages = [{"role": "user", "content": _instruction(row)}]
        prompt = tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True)
        inputs = tokenizer(prompt, return_tensors="pt").to("cuda")
        outcomes = []
        for attempt in range(3):
            with torch.inference_mode():
                out = model.generate(
                    **inputs, max_new_tokens=256, do_sample=True,
                    temperature=0.7, top_p=0.95,
                    pad_token_id=tokenizer.eos_token_id)
            text = tokenizer.decode(
                out[0][inputs["input_ids"].shape[1]:],
                skip_special_tokens=True)
            code = _extract_code(text)
            ok, output = _run_one(code, row, workdir)
            outcomes.append(ok)
            if attempt == 0 and len(samples) < 3:
                samples.append({"task_id": row["task_id"],
                                "raw": text[:800], "code": code[:800],
                                "output": output[:500]})
        for k in range(3):
            if any(outcomes[:k + 1]):
                passes[k] += 1
    return {
        "model": model_name,
        "eval_rows": len(rows),
        "pass_at_1": passes[0] / max(1, len(rows)),
        "pass_at_2": passes[1] / max(1, len(rows)),
        "pass_at_3": passes[2] / max(1, len(rows)),
        "passes": passes,
        "samples": samples,
    }


@app.local_entrypoint()
def main():
    print(json.dumps(run.remote(), indent=2)[:20000])
