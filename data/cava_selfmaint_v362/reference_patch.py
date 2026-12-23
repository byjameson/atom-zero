"""Reference patch 3: reject non-finite/bool/non-numeric ridge values."""
from __future__ import annotations

import argparse
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()

    path = Path(args.repo) / "src" / "atomzero" / "jepa.py"
    text = path.read_bytes().decode("utf-8")
    old = "\r\n".join([
        "    if ridge < 0:",
        '        raise ValueError("ridge must be >= 0")',
    ])
    new = "\r\n".join([
        "    if (isinstance(ridge, bool)",
        "            or not isinstance(ridge, (int, float))",
        "            or ridge != ridge",
        '            or ridge in (float("inf"), float("-inf"))',
        "            or ridge < 0):",
        '        raise ValueError("ridge must be >= 0")',
    ])
    assert text.count(old) == 1, f"anchor count {text.count(old)}"
    path.write_bytes(text.replace(old, new, 1).encode("utf-8"))
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
