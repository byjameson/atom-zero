"""Dense from-scratch LM trainer for the 150M scaling line.

This is a pilot trainer, not a product release path. It reads the uint16
pretraining corpus, samples random 512-token windows, and trains a dense
`TransformerLM` with gradient checkpointing and accumulation so the run fits a
6 GB GPU.

Usage:
  python research/train_dense_lm.py --corpus data/scratch_corpus_v1/tokens.bin \
    --out checkpoints/atom-zero-150m-pilot --steps 200
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
import torch

from atomzero.transformer import TransformerLM

ROOT = Path(__file__).resolve().parents[1]


def lr_at(step: int, total: int, base: float, warmup: int) -> float:
    if step < warmup:
        return base * (step + 1) / max(1, warmup)
    progress = (step - warmup) / max(1, total - warmup)
    return base * (0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * progress)))


def forward_checkpointed(model, x):
    b, t = x.shape
    pos = torch.arange(t, device=x.device)
    h = model.tok(x) + model.pos(pos)[None, :, :]
    mask = torch.triu(
        torch.full((t, t), float("-inf"), device=x.device), diagonal=1)
    for block in model.blocks:
        h = torch.utils.checkpoint.checkpoint(
            block, h, mask, use_reentrant=False)
    return model.head(model.ln(h))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", default="data/scratch_corpus_v1/tokens.bin")
    parser.add_argument("--out", default="checkpoints/atom-zero-150m-pilot")
    parser.add_argument("--dim", type=int, default=1024)
    parser.add_argument("--layers", type=int, default=12)
    parser.add_argument("--heads", type=int, default=16)
    parser.add_argument("--ff", type=int, default=4096)
    parser.add_argument("--seq", type=int, default=512)
    parser.add_argument("--batch", type=int, default=1)
    parser.add_argument("--grad-accum", type=int, default=8)
    parser.add_argument("--steps", type=int, default=200)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--warmup", type=int, default=20)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--log-every", type=int, default=10)
    parser.add_argument("--save-every", type=int, default=100)
    parser.add_argument("--max-tokens", type=int, default=0,
                        help="stop after this many sampled tokens (0 = steps)")
    args = parser.parse_args()

    corpus = ROOT / args.corpus
    data = np.memmap(corpus, dtype=np.uint16, mode="r")
    if len(data) < args.seq + 1:
        raise SystemExit("corpus is shorter than one sequence")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type != "cuda":
        raise SystemExit("this pilot trainer expects CUDA")
    rng = np.random.default_rng(args.seed)
    torch.manual_seed(args.seed)

    model = TransformerLM(8192, args.dim, args.layers, args.heads, args.ff,
                          max_seq=args.seq).to(device)
    params = sum(p.numel() for p in model.parameters())
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=args.lr, betas=(0.9, 0.95),
        weight_decay=0.1)
    scaler = torch.amp.GradScaler("cuda", enabled=True)
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    log = (out / "train_log.jsonl").open("w", encoding="utf-8", newline="\n")
    print(json.dumps({"params": params, "dim": args.dim,
                      "layers": args.layers, "seq": args.seq,
                      "corpus_tokens": int(len(data))}), flush=True)

    def sample():
        start = int(rng.integers(0, len(data) - args.seq - 1))
        ids = np.asarray(data[start:start + args.seq + 1], dtype=np.int64)
        x = torch.from_numpy(ids[:-1]).unsqueeze(0).to(device)
        y = torch.from_numpy(ids[1:]).unsqueeze(0).to(device)
        return x, y

    model.train()
    t0 = time.time()
    seen = 0
    for step in range(args.steps):
        lr = lr_at(step, args.steps, args.lr, args.warmup)
        for group in optimizer.param_groups:
            group["lr"] = lr
        optimizer.zero_grad(set_to_none=True)
        total_loss = 0.0
        for _ in range(args.grad_accum):
            x, y = sample()
            with torch.amp.autocast("cuda", dtype=torch.float16):
                logits = forward_checkpointed(model, x)
                loss = torch.nn.functional.cross_entropy(
                    logits.reshape(-1, logits.size(-1)), y.reshape(-1))
            scaler.scale(loss / args.grad_accum).backward()
            total_loss += float(loss.detach())
            seen += args.seq
        scaler.unscale_(optimizer)
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        scaler.step(optimizer)
        scaler.update()
        if step % args.log_every == 0 or step == args.steps - 1:
            elapsed = time.time() - t0
            row = {"step": step + 1, "loss": round(total_loss / args.grad_accum, 4),
                   "lr": round(lr, 8), "tokens": seen,
                   "tok_s": round(seen / max(elapsed, 1e-9), 1),
                   "elapsed_s": round(elapsed, 1)}
            print(json.dumps(row), flush=True)
            log.write(json.dumps(row) + "\n")
            log.flush()
        if (step + 1) % args.save_every == 0 or step == args.steps - 1:
            torch.save({"config": {"vocab": 8192, "dim": args.dim,
                                   "layers": args.layers, "heads": args.heads,
                                   "ff": args.ff, "max_seq": args.seq},
                        "state": model.state_dict(), "step": step + 1},
                       out / "model.pt")
        if args.max_tokens and seen >= args.max_tokens:
            break
    log.close()
    print(json.dumps({"saved": str(out / "model.pt"),
                      "steps": step + 1, "tokens": seen}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
