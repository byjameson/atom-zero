"""End-to-end smoke for research/portfolio_runner.py on one fresh agent task."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import modal

app = modal.App("atom-zero-portfolio-runner-smoke")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("git")
    .pip_install("torch", "transformers", "accelerate", "datasets",
                 "sentencepiece", "huggingface_hub", "peft", "pytest")
)
models = modal.Volume.from_name("atom-zero-models", create_if_missing=True)


@app.function(image=image, gpu="A10G", timeout=1800,
              volumes={"/models": models})
def run() -> dict:
    repo = Path("/root/atom-zero")
    if not repo.exists():
        subprocess.run(["git", "clone", "--depth", "1",
                        "https://github.com/byjameson/atom-zero.git",
                        str(repo)], check=True)
    sys.path.insert(0, str(repo))
    sys.path.insert(0, str(repo / "src"))
    os.chdir(repo)
    from research import portfolio_runner

    out = Path("/tmp/portfolio-smoke")
    out.mkdir(parents=True, exist_ok=True)
    code = portfolio_runner.main([
        "--source-dir", "examples/agent_loop_fresh/run_length_encode",
        "--target-file", "buggy.py",
        "--test-command", "python -m pytest test_buggy.py -q",
        "--adapter", "base=",
        "--adapter", "lora_v1=/models/atom-zero-mbpp-lora-15b",
        "--attempts", "2",
        "--device", "cuda",
        "--out", str(out / "fixed.py"),
        "--report", str(out / "report.json"),
    ])
    report = json.loads((out / "report.json").read_text(encoding="utf-8"))
    fixed = (out / "fixed.py").read_text(encoding="utf-8")
    return {"returncode": code, "report": report, "fixed": fixed[:4000]}


@app.local_entrypoint()
def main():
    print(json.dumps(run.remote(), indent=2)[:20000])
