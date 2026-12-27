"""Evaluate a dense checkpoint on the held-out chunks."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import torch
import torch.utils.checkpoint

from atomzero.transformer import transformer_from_config
from research.train_dense_lm import ChunkSampler, forward_checkpointed

ROOT = Path(__file__).resolve().parents[1]


def build_model(ckpt: dict):
    cfg = ckpt["config"]
    model = transformer_from_config(cfg)
    model.load_state_dict(ckpt["state"])
    return model, cfg


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--corpus", default="data/scratch_corpus_v2/tokens.bin")
    parser.add_argument("--chunks", type=int, default=64)
    args = parser.parse_args()
    data = np.memmap(ROOT / args.corpus, dtype=np.uint16, mode="r")
    ckpt = torch.load(ROOT / args.checkpoint, map_location="cpu",
                      weights_only=False)
    model, cfg = build_model(ckpt)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device).eval()
    sampler = ChunkSampler(len(data), cfg["max_seq"], 2026)
    starts = sampler.val[:args.chunks]
    total = 0.0
    with torch.no_grad():
        for start in starts:
            ids = np.asarray(data[start:start + cfg["max_seq"] + 1],
                             dtype=np.int64)
            x = torch.from_numpy(ids[:-1]).unsqueeze(0).to(device)
            y = torch.from_numpy(ids[1:]).unsqueeze(0).to(device)
            with torch.amp.autocast("cuda", dtype=torch.float16,
                                    enabled=device.type == "cuda"):
                logits = forward_checkpointed(model, x)
                loss = torch.nn.functional.cross_entropy(
                    logits.reshape(-1, logits.size(-1)), y.reshape(-1))
            total += float(loss)
    mean = total / len(starts)
    print(json.dumps({"checkpoint": args.checkpoint, "step": ckpt.get("step"),
                      "chunks": len(starts), "val_loss": round(mean, 4),
                      "perplexity": round(math.exp(mean), 2)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
