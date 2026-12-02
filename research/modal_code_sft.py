"""Run the coding-SFT experiment on a Modal GPU."""
from __future__ import annotations

import json
import os
import subprocess
import sys

import modal

app = modal.App("atom-zero-code-sft")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("git")
    .pip_install("torch", "huggingface_hub", "pytest", "numpy", "tokenizers")
)


@app.function(image=image, gpu="T4", timeout=3600)
def run() -> dict:
    from huggingface_hub import hf_hub_download

    work = "/root/work"
    os.makedirs(work, exist_ok=True)
    os.chdir(work)
    subprocess.run(
        ["git", "clone", "--depth", "1",
         "https://github.com/byjameson/atom-zero.git", "atom-zero"],
        check=True)
    repo = os.path.join(work, "atom-zero")
    subprocess.run([sys.executable, "research/build_agent_code_sft.py"],
                   cwd=repo, check=True, env={**os.environ, "PYTHONPATH": "src:."})

    for name in ("model.pt", "config.json", "chat_en_bpe8k.json"):
        path = hf_hub_download(repo_id="byjameson/atom-zero-300m",
                               filename=name)
        with open(path, "rb") as source, open(name, "wb") as target:
            while chunk := source.read(1 << 20):
                target.write(chunk)

    import torch
    checkpoint = torch.load("model.pt", map_location="cpu",
                            weights_only=False)
    os.makedirs("echo", exist_ok=True)
    payload = {"config": checkpoint["config"], "state": checkpoint["state"]}
    for key in ("step", "seen"):
        if key in checkpoint:
            payload[key] = checkpoint[key]
    torch.save(payload, "echo/model.pt")
    for name in ("chat_en_bpe8k.json", "config.json"):
        with open(name, "rb") as source, open(
                os.path.join("echo", name), "wb") as target:
            while chunk := source.read(1 << 20):
                target.write(chunk)

    train = subprocess.run(
        [sys.executable, "research/finetune_copy_control.py",
         "--base", os.path.join(work, "echo"),
         "--train", "data/agent_code_sft/train.jsonl",
         "--eval", "data/agent_code_sft/train.jsonl",
         "--out", os.path.join(work, "code3-sft"),
         "--steps", "60", "--lr", "2e-6", "--batch-size", "1",
         "--max-seq", "256", "--content-weight", "2.0", "--seed", "45",
         "--freeze", "first-half", "--device", "cuda",
         "--result", os.path.join(work, "sft_code3.json"),
         "--comparison", os.path.join(work, "sft_code3_compare.json")],
        cwd=repo, capture_output=True, text=True,
        env={**os.environ, "PYTHONPATH": "src:."})

    suites = {}
    for split in ("train", "holdout"):
        result = subprocess.run(
            [sys.executable, "research/agent_loop_suite.py",
             "--proposer", "model",
             "--checkpoint", os.path.join(work, "code3-sft"),
             "--device", "cuda", "--max-attempts", "2",
             "--split", split,
             "--out", os.path.join(work, f"suite_{split}.json")],
            cwd=repo, capture_output=True, text=True,
            env={**os.environ, "PYTHONPATH": "src:."})
        suites[split] = {
            "returncode": result.returncode,
            "stdout": result.stdout[-4000:],
            "stderr": result.stderr[-2000:],
        }
    return {
        "train_returncode": train.returncode,
        "train_stdout": train.stdout[-4000:],
        "train_stderr": train.stderr[-2000:],
        "suites": suites,
    }


@app.local_entrypoint()
def main():
    result = run.remote()
    print(json.dumps(result, indent=2)[:20000])
