"""Inspect and validate a dense-LM checkpoint before chaining or promotion.

Checks the config, step/token counters, finite weights, optimizer/scaler state,
and optionally computes a validation loss on the last chunks of the corpus.
Exit code 0 only if the checkpoint is structurally valid and all weights are
finite; a NaN checkpoint (the invalid 2xT4 session A) fails loudly.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from atomzero.transformer import TransformerLM  # noqa: E402


def inspect(payload: dict) -> dict:
    if "state" not in payload or "config" not in payload:
        raise SystemExit("checkpoint has no state/config")
    config = payload["config"]
    state = payload["state"]
    nonfinite = []
    params_state = 0
    params_unique = 0
    seen_ptrs = set()
    for name, tensor in state.items():
        params_state += int(tensor.numel())
        ptr = int(tensor.data_ptr())
        if ptr not in seen_ptrs:
            seen_ptrs.add(ptr)
            params_unique += int(tensor.numel())
        if tensor.is_floating_point() and not bool(torch.isfinite(tensor).all()):
            nonfinite.append(name)
    return {
        "config": config,
        "step": int(payload.get("step", -1)),
        "total_steps": int(payload.get("total_steps", -1)),
        "seen_tokens": int(payload.get("seen", -1)),
        "params": params_unique,
        "params_state": params_state,
        "has_optimizer": bool(payload.get("optimizer")),
        "has_scaler": bool(payload.get("scaler")),
        "nonfinite_tensors": nonfinite,
        "finite": not nonfinite,
    }


def val_loss(checkpoint: dict, corpus: Path, chunks: int, device: str) -> dict:
    config = checkpoint["config"]
    seq = int(config.get("max_seq", 512))
    data = np.memmap(corpus, dtype=np.uint16, mode="r")
    starts = np.arange(0, len(data) - seq - 1, seq + 1)
    if len(starts) < chunks + 1:
        raise SystemExit("corpus has too few chunks")
    starts = starts[-chunks:]
    model = TransformerLM(
        int(config["vocab"]), int(config["dim"]), int(config["layers"]),
        int(config["heads"]), int(config["ff"]), max_seq=seq)
    model.load_state_dict(checkpoint["state"])
    model.to(device).eval()
    total = 0.0
    with torch.no_grad():
        for start in starts:
            ids = np.asarray(data[start:start + seq + 1], dtype=np.int64)
            x = torch.from_numpy(ids[:-1]).unsqueeze(0).to(device)
            y = torch.from_numpy(ids[1:]).unsqueeze(0).to(device)
            with torch.amp.autocast("cuda", dtype=torch.float16,
                                    enabled=device == "cuda"):
                logits = model(x)
                loss = torch.nn.functional.cross_entropy(
                    logits.reshape(-1, logits.size(-1)), y.reshape(-1))
            total += float(loss)
    mean = total / len(starts)
    return {"val_loss": mean, "bpb": mean / math.log(2),
            "chunks": int(len(starts)), "seq": seq}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--corpus", default="data/scratch_corpus_v6/tokens.bin")
    parser.add_argument("--val-chunks", type=int, default=16)
    parser.add_argument("--device", default="auto",
                        choices=["auto", "cpu", "cuda"])
    parser.add_argument("--out", default="")
    args = parser.parse_args(argv)
    path = Path(args.checkpoint)
    if not path.is_file():
        raise SystemExit(f"missing checkpoint: {path}")
    device = args.device
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    payload = torch.load(path, map_location="cpu", weights_only=False)
    result = inspect(payload)
    result["checkpoint"] = str(path)
    result["device"] = device
    if result["finite"] and args.val_chunks > 0:
        corpus = Path(args.corpus)
        if corpus.is_file():
            try:
                result["val"] = val_loss(
                    payload, corpus, args.val_chunks, device)
            except Exception as exc:  # noqa: BLE001 - report, don't hide
                result["val_error"] = f"{type(exc).__name__}: {exc}"
        else:
            result["val_error"] = f"missing corpus: {corpus}"
    text = json.dumps(result, indent=2)
    print(text)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    return 0 if result["finite"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
