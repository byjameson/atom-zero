"""Average two compatible full checkpoints (model soup).

Both checkpoints must share the architecture and tokenizer. The output keeps
the first checkpoint's config and records the soup recipe in ``research``.
This is an inference-time ensemble experiment, not a training run.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import torch


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--a", required=True)
    parser.add_argument("--b", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--alpha", type=float, default=0.5,
                        help="weight of checkpoint a (1-alpha for b)")
    args = parser.parse_args(argv)

    a = torch.load(Path(args.a) / "model.pt", map_location="cpu",
                   weights_only=False)
    b = torch.load(Path(args.b) / "model.pt", map_location="cpu",
                   weights_only=False)
    if set(a["state"]) != set(b["state"]):
        raise SystemExit("state keys differ")
    state = {}
    for key, left in a["state"].items():
        right = b["state"][key]
        if torch.is_floating_point(left):
            state[key] = (args.alpha * left.float()
                          + (1.0 - args.alpha) * right.float()).to(left.dtype)
        else:
            state[key] = left
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    payload = {
        "config": a["config"],
        "state": state,
        "research": {
            "method": "model_soup",
            "a": str(args.a),
            "b": str(args.b),
            "alpha": args.alpha,
            "research_control": True,
        },
    }
    torch.save(payload, out / "model.pt")
    for name in ("chat_en_bpe8k.json", "config.json"):
        src = Path(args.a) / name
        if src.is_file():
            shutil.copy(src, out / name)
    (out / "soup.json").write_text(
        json.dumps(payload["research"], indent=1) + "\n", encoding="utf-8")
    print("soup", out, "alpha", args.alpha)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
