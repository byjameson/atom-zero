"""Strip optimizer/RNG state and save fp16 weights for transfer."""
from __future__ import annotations

import sys

import torch


def main() -> int:
    src, dst = sys.argv[1], sys.argv[2]
    ck = torch.load(src, map_location="cpu", weights_only=False)
    state = {key: value.half() for key, value in ck["state"].items()}
    torch.save({"config": ck["config"], "state": state,
                "step": ck.get("step"),
                "total_steps": ck.get("total_steps")}, dst)
    print("saved", dst)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
