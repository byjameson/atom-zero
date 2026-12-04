"""Bounded 6B continuation on Modal A100.

The ModelScope A10 remains the primary free run.  This app is for a paid,
time-boxed block: it materialises the HF corpus and the clean checkpoint on a
Modal volume, resumes the exact trainer with `--causal-sdpa --batch 64`
(82k tok/s on A100-40GB in the probe), stops after the requested steps, and
uploads the final checkpoint to a new private HF repo.

Example (cheap validation):
    modal run modal/atom_zero_train.py --steps 200 --batch 64 --run-name val1

A 10 h block is roughly 2.9B tokens; keep `steps` bounded and check the
dashboard while it runs.
"""
from __future__ import annotations

import modal

app = modal.App("atom-zero-6b-train")

volume = modal.Volume.from_name("atom-zero-6b-vol", create_if_missing=True)
hf_secret = modal.Secret.from_name("hf-token")

image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install("torch==2.5.1", "numpy", "huggingface_hub")
    .add_local_dir("src/atomzero", remote_path="/root/atomzero")
    .add_local_file("research/train_dense_lm.py",
                    remote_path="/root/research/train_dense_lm.py")
    .add_local_file("scripts/join_parts.py",
                    remote_path="/root/scripts/join_parts.py")
    .add_local_file("scripts/split_upload_6b_checkpoint.py",
                    remote_path="/root/scripts/split_upload_6b_checkpoint.py")
)

CONFIG = {
    "dim": 1280, "layers": 14, "heads": 16, "ff": 5120, "seq": 512,
    "steps": 183105, "total_steps": 190600, "lr": 3e-4, "warmup": 300,
}


def _ckpt_path(repo: str):
    from pathlib import Path

    return Path("/vol/ckpt") / repo.rsplit("/", 1)[-1] / "model.pt"


def _prepare(ckpt_repo: str) -> None:
    import os
    import subprocess
    import sys
    from pathlib import Path

    os.environ.setdefault("HF_HOME", "/vol/hf")
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    token = os.environ["HF_TOKEN"]

    corpus = Path("/vol/corpus/tokens.bin")
    if not corpus.exists():
        from huggingface_hub import hf_hub_download

        Path("/vol/corpus").mkdir(parents=True, exist_ok=True)
        print("downloading corpus to /vol/corpus", flush=True)
        hf_hub_download(
            "byjameson/atom-zero-corpus-v6", "tokens.bin",
            repo_type="dataset", local_dir="/vol/corpus", token=token)
        print("corpus ready", corpus.stat().st_size, flush=True)

    checkpoint = _ckpt_path(ckpt_repo)
    if not checkpoint.exists():
        checkpoint.parent.mkdir(parents=True, exist_ok=True)
        print("joining checkpoint", ckpt_repo, flush=True)
        subprocess.run([
            sys.executable, "/root/scripts/join_parts.py",
            "--repo", ckpt_repo,
            "--out", str(checkpoint), "--token", token,
        ], check=True)
        print("checkpoint ready", checkpoint.stat().st_size, flush=True)


@app.function(
    image=image, gpu="A100", timeout=43200, memory=32768,
    volumes={"/vol": volume}, secrets=[hf_secret])
def train(steps: int = 200, batch: int = 64, grad_accum: int = 1,
          save_every: int = 2000, run_name: str = "val1",
          ckpt_repo: str = "byjameson/atom-zero-6b-v6-ms-clean",
          upload: bool = True) -> dict:
    import json
    import os
    import subprocess
    import sys
    from pathlib import Path

    import torch

    _prepare(ckpt_repo)
    checkpoint = _ckpt_path(ckpt_repo)
    payload = torch.load(str(checkpoint), map_location="cpu",
                         weights_only=False)
    start_step = int(payload.get("step", 0))
    seen = int(payload.get("seen", 0))
    del payload
    tokens_per_step = batch * CONFIG["seq"] * grad_accum
    max_tokens = seen + steps * tokens_per_step

    run_dir = Path("/vol/runs") / run_name
    run_dir.mkdir(parents=True, exist_ok=True)
    if not (run_dir / "model.pt").exists():
        # Modal volumes do not support hardlinks; copy once into the run dir.
        import shutil
        shutil.copyfile(checkpoint, run_dir / "model.pt")

    cmd = [
        sys.executable, "/root/research/train_dense_lm.py",
        "--corpus", "/vol/corpus/tokens.bin", "--out", str(run_dir),
        "--dim", str(CONFIG["dim"]), "--layers", str(CONFIG["layers"]),
        "--heads", str(CONFIG["heads"]), "--ff", str(CONFIG["ff"]),
        "--seq", str(CONFIG["seq"]), "--batch", str(batch),
        "--grad-accum", str(grad_accum),
        "--steps", str(CONFIG["steps"]),
        "--total-steps", str(CONFIG["total_steps"]),
        "--lr", str(CONFIG["lr"]), "--warmup", str(CONFIG["warmup"]),
        "--save-every", str(save_every), "--val-every", "0",
        "--log-every", "50", "--causal-sdpa", "--no-checkpoint", "--resume",
        "--max-tokens", str(max_tokens),
    ]
    print("start", start_step, "seen", seen, "target_step",
          start_step + steps, "max_tokens", max_tokens, flush=True)
    subprocess.run(cmd, check=True, cwd="/root")

    rows = []
    log_path = run_dir / "train_log.jsonl"
    for line in log_path.read_text(
            encoding="utf-8", errors="replace").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    last = rows[-1] if rows else {}
    step = int(last.get("step", start_step + steps))
    result = {"run": run_name, "start_step": start_step, "step": step,
              "seen": last.get("seen", max_tokens), "last": last,
              "repo": "", "bytes": 0}
    volume.commit()

    if upload:
        repo = f"byjameson/atom-zero-6b-v6-modal-{step}"
        parts = Path(f"/vol/parts_{step}")
        if parts.exists():
            import shutil
            shutil.rmtree(parts)
        subprocess.run([
            sys.executable, "/root/scripts/split_upload_6b_checkpoint.py",
            "--checkpoint", str(run_dir / "model.pt"), "--repo", repo,
            "--parts-dir", str(parts), "--train-log", str(log_path),
        ], check=True)
        result["repo"] = repo
        result["bytes"] = (run_dir / "model.pt").stat().st_size
    return result


@app.local_entrypoint()
def main(steps: int = 200, batch: int = 64, grad_accum: int = 1,
         run_name: str = "val1",
         ckpt_repo: str = "byjameson/atom-zero-6b-v6-ms-clean",
         upload: bool = True):
    print(train.remote(steps=steps, batch=batch, grad_accum=grad_accum,
                       run_name=run_name, ckpt_repo=ckpt_repo,
                       upload=upload))
