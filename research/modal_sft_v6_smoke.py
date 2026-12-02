"""One-step SFT integration smoke for the v6 base (4.2.0 pipeline)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import modal

app = modal.App("atom-zero-v6-sft-smoke")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("git")
    .pip_install("torch", "numpy", "sentencepiece", "tokenizers")
)
models = modal.Volume.from_name("atom-zero-models", create_if_missing=True)


@app.function(image=image, gpu="A10G", timeout=3600,
              volumes={"/models": models})
def run() -> dict:
    repo = Path("/root/atom-zero")
    if not repo.exists():
        subprocess.run(["git", "clone", "--depth", "1",
                        "https://github.com/byjameson/atom-zero.git",
                        str(repo)], check=True)
    env = {**os.environ, "PYTHONPATH": f"{repo}:{repo / 'src'}",
           "PYTHONIOENCODING": "utf-8"}
    out = "/tmp/sft_smoke.json"
    cmp_path = "/tmp/sft_smoke_cmp.json"
    command = [
        sys.executable, "research/finetune_copy_control.py",
        "--base", "/models/atom-zero-300m-v6-1p5b",
        "--train", "/models/sft_v4/train.jsonl",
        "--eval", "/models/sft_v4/eval_heldout.jsonl",
        "--out", "/models/atom-zero-300m-v6-sft-smoke",
        "--steps", "1", "--lr", "2e-6", "--batch-size", "1",
        "--max-seq", "256", "--content-weight", "2.0", "--seed", "23",
        "--freeze", "first-half", "--cache-dir", "/models/sft_v4/pretok",
        "--device", "cuda", "--result", out, "--comparison", cmp_path,
    ]
    result = subprocess.run(command, cwd=repo, env=env, capture_output=True,
                            text=True, encoding="utf-8", errors="replace")
    report = None
    if Path(out).exists():
        report = json.loads(Path(out).read_text(encoding="utf-8"))
    comparison = None
    if Path(cmp_path).exists():
        comparison = json.loads(Path(cmp_path).read_text(encoding="utf-8"))
    models.commit()
    return {"returncode": result.returncode,
            "tail": (result.stdout + result.stderr)[-5000:],
            "result": report, "comparison": comparison}


@app.local_entrypoint()
def main():
    print(json.dumps(run.remote(), indent=2)[:20000])
