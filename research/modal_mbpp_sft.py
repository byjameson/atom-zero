"""MBPP code SFT and pass@k evaluation on a Modal T4."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import modal

app = modal.App("atom-zero-mbpp-sft")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("git")
    .pip_install("torch", "huggingface_hub", "datasets", "pytest",
                 "numpy", "tokenizers")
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


def _inference_prompt(row: dict) -> str:
    return f"<|user|> {_instruction(row)} <|assistant|>"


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


@app.function(image=image, gpu="T4", timeout=7200)
def run() -> dict:
    from datasets import load_dataset
    from huggingface_hub import hf_hub_download

    work = Path("/root/work")
    work.mkdir(parents=True, exist_ok=True)
    os.chdir(work)
    subprocess.run(
        ["git", "clone", "--depth", "1",
         "https://github.com/byjameson/atom-zero.git", "atom-zero"],
        check=True)
    repo = work / "atom-zero"

    data = load_dataset("google-research-datasets/mbpp", "full")
    eval_rows = list(data["test"])[:30]
    train_rows = list(data["train"]) + list(data["test"])[30:]
    sft = []
    for row in train_rows:
        sft.append({"user": _instruction(row), "assistant": row["code"]})
    sft_path = repo / "data/mbpp_sft/train.jsonl"
    sft_path.parent.mkdir(parents=True, exist_ok=True)
    sft_path.write_text(
        "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in sft),
        encoding="utf-8")
    eval_path = repo / "data/mbpp_sft/eval.jsonl"
    eval_path.write_text(
        "".join(json.dumps(item, ensure_ascii=False) + "\n"
                for item in sft[:20]), encoding="utf-8")

    for name in ("model.pt", "config.json", "chat_en_bpe8k.json"):
        path = hf_hub_download(repo_id="byjameson/atom-zero-300m",
                               filename=name)
        with open(path, "rb") as source, open(work / name, "wb") as target:
            while chunk := source.read(1 << 20):
                target.write(chunk)

    import torch
    checkpoint = torch.load(work / "model.pt", map_location="cpu",
                            weights_only=False)
    echo = work / "echo"
    echo.mkdir(parents=True, exist_ok=True)
    payload = {"config": checkpoint["config"], "state": checkpoint["state"]}
    for key in ("step", "seen"):
        if key in checkpoint:
            payload[key] = checkpoint[key]
    torch.save(payload, echo / "model.pt")
    for name in ("chat_en_bpe8k.json", "config.json"):
        with open(work / name, "rb") as source, open(
                echo / name, "wb") as target:
            while chunk := source.read(1 << 20):
                target.write(chunk)

    train = subprocess.run(
        [sys.executable, "research/finetune_copy_control.py",
         "--base", str(echo), "--train", str(sft_path),
         "--eval", str(eval_path), "--out", str(work / "mbpp-sft"),
         "--steps", "1200", "--lr", "1e-6", "--batch-size", "1",
         "--max-seq", "384", "--content-weight", "2.0", "--seed", "47",
         "--freeze", "none", "--device", "cuda",
         "--result", str(work / "mbpp_sft_result.json"),
         "--comparison", str(work / "mbpp_sft_compare.json")],
        cwd=repo, capture_output=True, text=True,
        env={**os.environ, "PYTHONPATH": "src:."})

    sys.path.insert(0, str(repo / "src"))
    sys.path.insert(0, str(repo))
    from atomzero.transformer import generate as sample_generate
    from research import product_suite
    ckpt = work / "mbpp-sft"
    model, tok = product_suite._load_checkpoint(
        str(ckpt), device="cuda",
        tokenizer=product_suite._checkpoint_tokenizer(str(ckpt)))

    workdir = Path(tempfile.mkdtemp(prefix="mbpp-eval-"))
    passes = [0, 0, 0]
    samples = []
    for index, row in enumerate(eval_rows, 1):
        prompt = _inference_prompt(row)
        outcomes = []
        for attempt in range(3):
            if attempt == 0:
                text = product_suite.generate(model, tok, prompt, 256)
            else:
                text, _stop = sample_generate(
                    model, tok, prompt, max_new=256, temperature=0.7,
                    top_k=40, repetition_penalty=1.1)
            code = _extract_code(text)
            ok, output = _run_one(code, row, workdir)
            outcomes.append(ok)
            if attempt == 0 and len(samples) < 3:
                samples.append({"task_id": row["task_id"],
                                "raw": text[:800],
                                "code": code[:800],
                                "output": output[:500]})
        for k in range(3):
            if any(outcomes[:k + 1]):
                passes[k] += 1
        if index % 10 == 0:
            print("eval", index, passes, flush=True)

    return {
        "train_returncode": train.returncode,
        "train_tail": (train.stdout + train.stderr)[-2500:],
        "train_rows": len(sft),
        "eval_rows": len(eval_rows),
        "pass_at_1": passes[0] / max(1, len(eval_rows)),
        "pass_at_2": passes[1] / max(1, len(eval_rows)),
        "pass_at_3": passes[2] / max(1, len(eval_rows)),
        "passes": passes,
        "samples": samples,
    }


@app.local_entrypoint()
def main():
    result = run.remote()
    print(json.dumps(result, indent=2)[:20000])
