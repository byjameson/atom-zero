"""Average checkpoints from the same lineage (weight-space merge)."""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", nargs="+", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--weights", nargs="*", type=float, default=None)
    args = parser.parse_args()

    paths = [ROOT / p if not Path(p).is_absolute() else Path(p)
             for p in args.inputs]
    checkpoints = [torch.load(p / "model.pt", map_location="cpu",
                              weights_only=False) for p in paths]
    weights = args.weights or [1.0] * len(checkpoints)
    if len(weights) != len(checkpoints):
        raise SystemExit("weights must match inputs")
    total = sum(weights)
    weights = [w / total for w in weights]

    base = checkpoints[0]
    state = {}
    for key, value in base["state"].items():
        if not torch.is_floating_point(value):
            state[key] = value
            continue
        merged = torch.zeros_like(value, dtype=torch.float32)
        for weight, checkpoint in zip(weights, checkpoints):
            merged += weight * checkpoint["state"][key].float()
        state[key] = merged.to(value.dtype)

    config = dict(base.get("config") or {})
    config["merge"] = {"inputs": [str(p) for p in paths],
                       "weights": weights, "method": "checkpoint_average"}
    research = dict(base.get("research") or {})
    research["merge"] = config["merge"]
    out = ROOT / args.out if not Path(args.out).is_absolute() else Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    torch.save({"config": config, "state": state, "research": research},
               out / "model.pt")
    tokenizer = next((p / "chat_en_bpe8k.json" for p in paths
                      if (p / "chat_en_bpe8k.json").is_file()), None)
    if tokenizer:
        shutil.copy2(tokenizer, out / "chat_en_bpe8k.json")
    (out / "config.json").write_text(
        json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "inputs": len(paths),
                      "weights": weights,
                      "bytes": (out / "model.pt").stat().st_size}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
