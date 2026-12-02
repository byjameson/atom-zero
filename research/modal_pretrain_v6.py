"""1.5B-token v6-mix pretrain (300M) on Modal, resumable.

This is the corpus de-risking run before the full 6B token budget. It trains
the same 286.6M architecture on 1.5B tokens of the v6 mix with a cosine
schedule ending at 45,777 steps (32,768 tokens/step). Checkpoints are written
to the models volume and committed every five minutes.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from pathlib import Path

import modal

app = modal.App("atom-zero-pretrain-v6-1p5b")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("git")
    .pip_install("torch", "numpy", "huggingface_hub")
)
models = modal.Volume.from_name("atom-zero-models", create_if_missing=True)
CORPUS_DIR = Path("/models/corpus_v6")
CORPUS = CORPUS_DIR / "tokens.bin"
OUT = Path("/models/atom-zero-300m-v6-1p5b")
STEPS = 45777


def _train() -> dict:
    repo = Path("/root/atom-zero")
    if not repo.exists():
        subprocess.run(["git", "clone", "--depth", "1",
                        "https://github.com/byjameson/atom-zero.git",
                        str(repo)], check=True)
    os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
    os.environ["HF_HOME"] = "/tmp/hf"
    CORPUS_DIR.mkdir(parents=True, exist_ok=True)
    if not CORPUS.exists():
        from huggingface_hub import hf_hub_download
        print("downloading corpus v6", flush=True)
        hf_hub_download(
            repo_id="byjameson/atom-zero-corpus-v6", filename="tokens.bin",
            repo_type="dataset", local_dir=str(CORPUS_DIR))
        models.commit()
        print("corpus bytes", CORPUS.stat().st_size, flush=True)
    if CORPUS.stat().st_size != 12_000_007_500:
        raise SystemExit(f"unexpected corpus size {CORPUS.stat().st_size}")

    OUT.mkdir(parents=True, exist_ok=True)
    stop = threading.Event()

    def committer():
        while not stop.wait(300):
            try:
                models.commit()
                print("volume committed", flush=True)
            except Exception as exc:  # keep training alive
                print("commit failed", exc, flush=True)

    thread = threading.Thread(target=committer, daemon=True)
    thread.start()
    env = {**os.environ, "PYTHONPATH": f"{repo}:{repo / 'src'}",
           "PYTHONIOENCODING": "utf-8"}
    command = [
        sys.executable, "research/train_dense_lm.py",
        "--corpus", str(CORPUS), "--out", str(OUT),
        "--dim", "1280", "--layers", "14", "--heads", "16", "--ff", "5120",
        "--seq", "512", "--batch", "32", "--grad-accum", "2",
        "--steps", str(STEPS), "--lr", "3e-4", "--warmup", "300",
        "--save-every", "500", "--val-every", "500", "--log-every", "50",
        "--no-checkpoint", "--resume",
    ]
    print("run", " ".join(command), flush=True)
    result = subprocess.run(command, cwd=repo, env=env, capture_output=True,
                            text=True, encoding="utf-8", errors="replace")
    stop.set()
    models.commit()
    tail = (result.stdout + result.stderr)[-6000:]
    log_path = OUT / "train_log.jsonl"
    last = []
    if log_path.exists():
        last = log_path.read_text(encoding="utf-8").splitlines()[-5:]
    return {"returncode": result.returncode, "tail": tail, "last": last}


@app.function(image=image, gpu="A100", timeout=28800,
              volumes={"/models": models})
def train_a100() -> dict:
    return _train()


@app.function(image=image, gpu="A10G", timeout=57600,
              volumes={"/models": models})
def train_a10g() -> dict:
    return _train()


@app.local_entrypoint()
def main(gpu: str = "a100"):
    result = train_a100.remote() if gpu == "a100" else train_a10g.remote()
    print(json.dumps(result, indent=2)[:20000])
