"""Throughput comparison: dense 63M baseline vs parameter-matched modern block.

Runs training-shaped optimizer steps (fp16 autocast, causal SDPA, no gradient
checkpointing, gradient accumulation) for the dense (ff=3072) and modern
(ff=2048, modern_block=True) 63M configs and reports median tokens/s.

Example:
  python research/bench_modern_throughput.py --batch 8 --seq 512 \
    --grad-accum 8 --steps 2 --warmup 2 --trials 3
"""
from __future__ import annotations

import argparse
import gc
import json
import statistics
import sys
import time
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from atomzero.transformer import TransformerLM  # noqa: E402


def _build(arch: str, dim: int, layers: int, heads: int, seq: int,
           vocab: int, causal_sdpa: bool) -> TransformerLM:
    if arch == "dense":
        return TransformerLM(
            vocab, dim, layers, heads, 3072, max_seq=seq,
            causal_sdpa=causal_sdpa)
    return TransformerLM(
        vocab, dim, layers, heads, 2048, max_seq=seq,
        causal_sdpa=causal_sdpa, modern_block=True)


def _measure(model: TransformerLM, x: torch.Tensor, y: torch.Tensor,
             steps: int, grad_accum: int, warmup: int, trials: int,
             optimizer_name: str) -> dict:
    if optimizer_name == "muon":
        from atomzero.muon import build_optimizer
        optimizer = build_optimizer(model, "muon", lr=0.02)
    else:
        optimizer = torch.optim.AdamW(model.parameters(), lr=6e-4)
    criterion = torch.nn.functional.cross_entropy

    def step():
        optimizer.zero_grad(set_to_none=True)
        for _ in range(grad_accum):
            with torch.amp.autocast("cuda", dtype=torch.float16):
                logits = model(x)
                loss = criterion(logits.reshape(-1, logits.size(-1)),
                                 y.reshape(-1))
            (loss / grad_accum).backward()
        optimizer.step()

    for _ in range(warmup):
        step()
    torch.cuda.synchronize()
    tok_per_s = []
    for _ in range(trials):
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()
        t0 = time.perf_counter()
        for _ in range(steps):
            step()
        torch.cuda.synchronize()
        dt = time.perf_counter() - t0
        tokens = x.numel() * grad_accum * steps
        tok_per_s.append(round(tokens / dt, 1))
    return {
        "tok_s": round(statistics.median(tok_per_s), 1),
        "tok_s_trials": tok_per_s,
        "peak_allocated_gb": round(
            torch.cuda.max_memory_allocated() / 1e9, 2),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=int, default=32)
    parser.add_argument("--seq", type=int, default=512)
    parser.add_argument("--dim", type=int, default=768)
    parser.add_argument("--layers", type=int, default=8)
    parser.add_argument("--heads", type=int, default=12)
    parser.add_argument("--vocab", type=int, default=8192)
    parser.add_argument("--grad-accum", type=int, default=8)
    parser.add_argument("--steps", type=int, default=2)
    parser.add_argument("--warmup", type=int, default=2)
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--optimizer", choices=("adamw", "muon"),
                        default="adamw")
    parser.add_argument("--no-causal-sdpa", action="store_true")
    parser.add_argument("--tag", default="")
    args = parser.parse_args()
    if not torch.cuda.is_available():
        print(json.dumps({"error": "CUDA is required"}))
        return 2

    causal_sdpa = not args.no_causal_sdpa
    torch.manual_seed(0)
    x = torch.randint(0, args.vocab, (args.batch, args.seq),
                      device="cuda")
    y = torch.randint(0, args.vocab, (args.batch, args.seq),
                      device="cuda")

    result = {
        "tag": args.tag,
        "batch": args.batch,
        "seq": args.seq,
        "grad_accum": args.grad_accum,
        "causal_sdpa": causal_sdpa,
        "optimizer": args.optimizer,
        "dense": {},
        "modern": {},
    }
    # Measure one arm at a time so the benchmark fits 6 GB cards; warmup plus
    # the per-trial median cancels startup/clock noise.
    for arch in ("dense", "modern"):
        torch.manual_seed(0)
        model = _build(arch, args.dim, args.layers, args.heads, args.seq,
                       args.vocab, causal_sdpa).cuda()
        model.train()
        result[arch] = _measure(
            model, x, y, args.steps, args.grad_accum, args.warmup,
            args.trials, args.optimizer)
        del model
        gc.collect()
        torch.cuda.empty_cache()
    dense = result["dense"]["tok_s"]
    modern = result["modern"]["tok_s"]
    result["modern_over_dense"] = round(modern / dense, 3) if dense else 0.0
    result["dense_over_modern"] = round(dense / modern, 3) if modern else 0.0
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
