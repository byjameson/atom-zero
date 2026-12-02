"""MBPP test-feedback retry loop with the 1.5B bridge on a Modal T4."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import modal

app = modal.App("atom-zero-mbpp-loop-15b")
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
        return result.returncode == 0, (result.stdout + result.stderr)[-1200:]
    except subprocess.TimeoutExpired:
        return False, "timeout"


@app.function(image=image, gpu="T4", timeout=3600)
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

    rows = list(load_dataset("google-research-datasets/mbpp", "full")["test"])[:12]
    workdir = Path(tempfile.mkdtemp(prefix="mbpploop15-"))
    results = []
    pass1 = pass2 = 0
    for row in rows:
        outcomes = []
        texts = []
        failures = []
        prompt = tokenizer.apply_chat_template(
            [{"role": "user", "content": _instruction(row)}],
            tokenize=False, add_generation_prompt=True)
        for attempt in range(2):
            inputs = tokenizer(prompt, return_tensors="pt").to("cuda")
            with torch.inference_mode():
                out = model.generate(
                    **inputs, max_new_tokens=256, do_sample=False,
                    pad_token_id=tokenizer.eos_token_id)
            text = tokenizer.decode(
                out[0][inputs["input_ids"].shape[1]:],
                skip_special_tokens=True)
            code = _extract_code(text)
            ok, output = _run_one(code, row, workdir)
            outcomes.append(ok)
            texts.append({"attempt": attempt + 1, "raw": text[:1200],
                          "code": code[:1200], "output": output[:800]})
            if ok:
                break
            failures.append(output)
            prompt = tokenizer.apply_chat_template(
                [{"role": "user", "content": _instruction(row)},
                 {"role": "assistant", "content": code},
                 {"role": "user", "content":
                  "This code failed the tests:\n" + output[-1200:]
                  + "\nFix it. Return only the complete function code."}],
                tokenize=False, add_generation_prompt=True)
        pass1 += int(outcomes[0])
        pass2 += int(any(outcomes))
        results.append({"task_id": row["task_id"], "outcomes": outcomes,
                        "attempts": texts})
        print(row["task_id"], outcomes, flush=True)
    return {
        "model": model_name,
        "eval_rows": len(rows),
        "pass_at_1": pass1 / max(1, len(rows)),
        "pass_at_2_feedback": pass2 / max(1, len(rows)),
        "passes": [pass1, pass2],
        "results": results,
    }


@app.local_entrypoint()
def main():
    print(json.dumps(run.remote(), indent=2)[:20000])
