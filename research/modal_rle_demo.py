"""Skill-acquisition demo: can a specialist fix run-length encoding while
the portfolio keeps its old skills? Tests 20 held-out RLE cases.

This is a transfer/demo eval, not a new training run. The base model is the
"before"; the v1/v2/v3/v4 adapters are the specialists; the portfolio uses
the execution verifier per case.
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

app = modal.App("atom-zero-rle-demo")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install("torch", "transformers", "accelerate", "sentencepiece",
                 "huggingface_hub", "peft")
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
    ("distill_v3", "/models/atom-zero-distill-v3"),
    ("distill_v4_pilot", "/models/atom-zero-selfdistill-v4"),
]
CASES = [
    ("aaabb", "a3b2"), ("abc", "a1b1c1"), ("", ""), ("a", "a1"),
    ("aaaa", "a4"), ("aabbaa", "a2b2a2"), ("abbbbc", "a1b4c1"),
    ("zzxxyy", "z2x2y2"), ("abcd", "a1b1c1d1"), ("aaabbbccc", "a3b3c3"),
    ("baa", "b1a2"), ("cc", "c2"), ("xyzzy", "x1y1z2y1"),
    ("qwwq", "q1w2q1"), ("lorem", "l1o1r1e1m1"),
    ("aabbccddee", "a2b2c2d2e2"), ("zzz", "z3"), ("abccba", "a1b1c2b1a1"),
    ("111222", "1323"), ("xyy", "x1y2"),
]
BUGGY = (
    "def run_length_encode(text):\n"
    "    \"\"\"Encode runs as character plus count, e.g. aaabb -> a3b2.\"\"\"\n"
    "    return ''.join(f'{char}{text.count(char)}' for char in text)\n")


def _extract(text: str) -> str:
    match = re.search(r"```(?:python)?\s*(.*?)```", text, re.DOTALL)
    body = match.group(1) if match else text
    lines = body.splitlines()
    for index, line in enumerate(lines):
        if line.lstrip().startswith(("def ", "import ", "from ")):
            return "\n".join(lines[index:]).strip() + "\n"
    return body.strip() + "\n"


def _test(code: str, workdir: Path) -> tuple[int, dict]:
    path = workdir / "rle.py"
    path.write_text(code, encoding="utf-8")
    passed = {}
    for text_value, expected in CASES:
        script = (
            "from rle import run_length_encode\n"
            f"assert run_length_encode({text_value!r}) == {expected!r}\n")
        test_path = workdir / "check.py"
        test_path.write_text(script, encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(test_path)], cwd=workdir,
            capture_output=True, text=True, timeout=10,
            env={"PATH": os.environ.get("PATH", ""),
                 "PYTHONIOENCODING": "utf-8"})
        passed[text_value] = result.returncode == 0
    return sum(passed.values()), passed


@app.function(image=image, gpu="A10G", timeout=3600,
              volumes={"/models": models, "/skills": skills})
def run() -> dict:
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    prompt = (
        "Fix this Python function so it passes the tests. Return only the "
        "complete fixed function code in one Python code block.\n\n"
        f"File: rle.py\n{BUGGY}\n\n"
        "Test failure:\n"
        "assert run_length_encode('aaabb') == 'a3b2'\n"
        "AssertionError: got 'a5b3'\n")
    workdir = Path(tempfile.mkdtemp(prefix="rle-"))
    report = {}
    all_passes = {case: [] for case, _ in CASES}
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
        best = 0
        best_pass = {}
        first = 0
        samples = []
        current_prompt = prompt
        for index in range(2):
            inputs = tokenizer(current_prompt, return_tensors="pt").to("cuda")
            with torch.inference_mode():
                output = model.generate(
                    **inputs, max_new_tokens=256, do_sample=False,
                    pad_token_id=tokenizer.eos_token_id)
            code = _extract(tokenizer.decode(
                output[0][inputs["input_ids"].shape[1]:],
                skip_special_tokens=True))
            count, passed = _test(code, workdir)
            samples.append({"sample": index + 1, "passed_cases": count,
                            "code": code})
            if index == 0:
                first = count
            if count > best:
                best, best_pass = count, passed
            for case, ok in passed.items():
                if ok:
                    all_passes[case].append(label)
            if count == len(CASES):
                break
            current_prompt = (
                prompt + "\n\nPrevious attempt:\n" + code
                + "\n\nThis code failed the tests. Fix it. Return only the "
                  "complete function code.")
        report[label] = {
            "first_sample_cases": first,
            "best_sample_cases": best,
            "total_cases": len(CASES),
            "samples": samples,
        }
        print("rle", label, first, best, flush=True)
        del model
        torch.cuda.empty_cache()

    portfolio = sum(1 for case, _ in CASES if all_passes[case])
    portfolio_pass = {case: bool(all_passes[case]) for case, _ in CASES}
    report["portfolio"] = {"cases": portfolio, "total_cases": len(CASES),
                           "per_case": portfolio_pass}
    report["cases"] = CASES
    report["buggy"] = BUGGY
    report["prompt"] = prompt
    (Path("/skills") / "rle_demo.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    skills.commit()
    return report


@app.local_entrypoint()
def main():
    print(json.dumps(run.remote(), indent=2)[:20000])
