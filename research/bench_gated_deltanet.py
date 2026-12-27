"""Microbenchmark Gated DeltaNet vs full causal attention mixers.

Default shapes match the requested throughput check: seq=512, batch=32,
dim=768, heads=12. Measures a single sequence-mixer layer on CPU and CUDA.
This is a speed sanity check, not a training benchmark; use the 63M screen for
loss/quality evidence.

Example:
  python research/bench_gated_deltanet.py --device cuda --iters 3
  python research/bench_gated_deltanet.py --device cpu --iters 1
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from atomzero.gated_deltanet import GatedDeltaNet  # noqa: E402
from atomzero.transformer import Block  # noqa: E402


def _sync(device: torch.device) -> None:
    if device.type == "cuda":
        torch.cuda.synchronize(device)


def _measure(device: torch.device, iters: int, warmup: int, fn) -> dict:
    for _ in range(warmup):
        fn()
    _sync(device)
    times = []
    for _ in range(iters):
        t0 = time.perf_counter()
        fn()
        _sync(device)
        times.append(time.perf_counter() - t0)
    median = statistics.median(times)
    return {"seconds": round(median, 5),
            "seconds_all": [round(x, 5) for x in times],
            "tok_per_s": round(0.0 if median <= 0 else 1.0 / median, 1)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seq", type=int, default=512)
    parser.add_argument("--batch", type=int, default=32)
    parser.add_argument("--dim", type=int, default=768)
    parser.add_argument("--heads", type=int, default=12)
    parser.add_argument("--ff", type=int, default=3072)
    parser.add_argument("--chunk-size", type=int, default=64)
    parser.add_argument("--impl", default="chunk",
                        choices=["chunk", "recurrent"])
    parser.add_argument("--device", default="auto",
                        choices=["auto", "cpu", "cuda"])
    parser.add_argument("--dtype", default="float32",
                        choices=["float32", "float16", "bfloat16"])
    parser.add_argument("--iters", type=int, default=3)
    parser.add_argument("--warmup", type=int, default=2)
    parser.add_argument("--include-recurrent", action="store_true",
                        help="also time the step-by-step recurrent path")
    args = parser.parse_args()

    device_name = args.device
    if device_name == "auto":
        device_name = "cuda" if torch.cuda.is_available() else "cpu"
    device = torch.device(device_name)
    dtype = getattr(torch, args.dtype)
    if device.type == "cpu" and dtype != torch.float32:
        dtype = torch.float32
    torch.manual_seed(0)
    tokens = args.batch * args.seq

    def report(name: str, fn_fwd, fn_fwd_bwd) -> dict:
        entry = {
            "name": name,
            "fwd": _measure(device, args.iters, args.warmup, fn_fwd),
            "fwd_bwd": _measure(device, args.iters, args.warmup,
                                fn_fwd_bwd),
        }
        entry["fwd"]["tok_per_s"] = round(
            tokens / max(entry["fwd"]["seconds"], 1e-9), 1)
        entry["fwd_bwd"]["tok_per_s"] = round(
            tokens / max(entry["fwd_bwd"]["seconds"], 1e-9), 1)
        print(json.dumps(entry, sort_keys=True), flush=True)
        return entry

    rows = []
    x = torch.randn(args.batch, args.seq, args.dim, device=device,
                    dtype=dtype)

    gdn = GatedDeltaNet(args.dim, args.heads,
                        chunk_size=args.chunk_size, impl=args.impl).to(
                            device=device, dtype=dtype)
    gdn.eval()

    def gdn_fwd():
        with torch.no_grad():
            return gdn(x)

    def gdn_fwd_bwd():
        gdn.zero_grad(set_to_none=True)
        y = gdn(x)
        y.float().pow(2).mean().backward()

    rows.append(report(f"gated_deltanet_{args.impl}", gdn_fwd, gdn_fwd_bwd))

    if args.include_recurrent and args.impl != "recurrent":
        rec = GatedDeltaNet(args.dim, args.heads,
                            chunk_size=args.chunk_size,
                            impl="recurrent").to(device=device, dtype=dtype)
        rec.load_state_dict(gdn.state_dict())
        rec.eval()

        def rec_fwd():
            with torch.no_grad():
                return rec(x)

        def rec_fwd_bwd():
            rec.zero_grad(set_to_none=True)
            y = rec(x)
            y.float().pow(2).mean().backward()

        rows.append(report("gated_deltanet_recurrent", rec_fwd, rec_fwd_bwd))

    dense = Block(args.dim, args.heads, args.ff, causal_sdpa=True).to(
        device=device, dtype=dtype)
    dense.eval()

    def dense_fwd():
        with torch.no_grad():
            return dense._causal_attention(x)

    def dense_fwd_bwd():
        dense.zero_grad(set_to_none=True)
        y = dense._causal_attention(x)
        y.float().pow(2).mean().backward()

    rows.append(report("full_causal_attention", dense_fwd, dense_fwd_bwd))

    summary = {
        "device": str(device),
        "dtype": str(dtype).replace("torch.", ""),
        "seq": args.seq,
        "batch": args.batch,
        "tokens": tokens,
        "dim": args.dim,
        "heads": args.heads,
        "chunk_size": args.chunk_size,
        "iters": args.iters,
        "rows": rows,
    }
    if device.type == "cuda":
        summary["max_memory_allocated_mb"] = round(
            torch.cuda.max_memory_allocated(device) / 1e6, 1)
    print(json.dumps({"summary": summary}, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
