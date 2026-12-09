"""Weight-space interpolation of two PEFT adapters with matching shapes.

    python research/interpolate_adapters.py \
        --a tmp/interp_base_r32_05/adapter \
        --b tmp/continual_update2_r32/adapter \
        --alpha 0.5 --out tmp/interp_update2_05/adapter
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from safetensors.torch import load_file, save_file


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--a", required=True)
    parser.add_argument("--b", required=True)
    parser.add_argument("--alpha", type=float, default=0.5)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    a_dir, b_dir, out = Path(args.a), Path(args.b), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for path in a_dir.iterdir():
        if path.is_file() and path.name != "adapter_model.safetensors":
            shutil.copy2(path, out / path.name)
    a = load_file(a_dir / "adapter_model.safetensors")
    b = load_file(b_dir / "adapter_model.safetensors")
    if set(a) != set(b):
        raise SystemExit("adapter tensor keys do not match")
    alpha = float(args.alpha)
    merged = {
        key: (a[key].float() * alpha + b[key].float() * (1.0 - alpha))
        .to(a[key].dtype)
        for key in a
    }
    save_file(merged, out / "adapter_model.safetensors")
    print("interpolated", len(merged), "tensors ->", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
