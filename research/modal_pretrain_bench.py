"""Throughput check for the 300M v6 pretrain on Modal GPUs."""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import modal

app = modal.App("atom-zero-pretrain-bench")
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("git")
    .pip_install("torch", "numpy")
)


def _bench(batch: int = 8, accum: int = 8, checkpoint: bool = True) -> dict:
    repo = Path("/root/atom-zero")
    if not repo.exists():
        subprocess.run(["git", "clone", "--depth", "1",
                        "https://github.com/byjameson/atom-zero.git",
                        str(repo)], check=True)
    sys.path.insert(0, str(repo))
    sys.path.insert(0, str(repo / "src"))
    import torch
    from atomzero.transformer import TransformerLM
    from research.train_dense_lm import forward_checkpointed

    model = TransformerLM(8192, 1280, 14, 16, 5120, max_seq=512).cuda()
    model.train()
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4,
                                  betas=(0.9, 0.95), weight_decay=0.1)
    scaler = torch.amp.GradScaler("cuda", enabled=True)
    batch, seq, accum = batch, 512, accum
    x = torch.randint(0, 8192, (batch, seq), device="cuda")
    y = torch.randint(0, 8192, (batch, seq), device="cuda")

    def step():
        optimizer.zero_grad(set_to_none=True)
        for _ in range(accum):
            with torch.amp.autocast("cuda", dtype=torch.float16):
                logits = (forward_checkpointed(model, x) if checkpoint
                          else model(x))
                loss = torch.nn.functional.cross_entropy(
                    logits.reshape(-1, logits.size(-1)), y.reshape(-1))
            scaler.scale(loss / accum).backward()
        scaler.unscale_(optimizer)
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        scaler.step(optimizer)
        scaler.update()

    for _ in range(3):
        step()
    torch.cuda.synchronize()
    started = time.time()
    steps = 10
    for _ in range(steps):
        step()
    torch.cuda.synchronize()
    elapsed = time.time() - started
    tokens = steps * batch * accum * seq
    return {
        "gpu": torch.cuda.get_device_name(0),
        "steps": steps,
        "seconds": round(elapsed, 2),
        "tokens": tokens,
        "tok_s": round(tokens / elapsed, 1),
        "hours_1p5b": round(1_500_000_000 / (tokens / elapsed) / 3600, 2),
    }


@app.function(image=image, gpu="A100", timeout=900)
def bench_a100() -> dict:
    return _bench(8, 8)


@app.function(image=image, gpu="A100", timeout=900)
def bench_a100_b16() -> dict:
    return _bench(16, 4)


@app.function(image=image, gpu="A100", timeout=900)
def bench_a100_b32() -> dict:
    return _bench(32, 2)


@app.function(image=image, gpu="A100", timeout=900)
def bench_a100_b32_nockpt() -> dict:
    return _bench(32, 2, checkpoint=False)


@app.function(image=image, gpu="A10G", timeout=900)
def bench_a10g() -> dict:
    return _bench(8, 8)


@app.local_entrypoint()
def main():
    print(json.dumps({"a100_b32": bench_a100_b32.remote(),
                      "a100_b32_nockpt": bench_a100_b32_nockpt.remote()},
                     indent=2))
