"""Reference patch 2: avoid float overflow in reliability._support_ratio."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/reliability.py"
OLD = '''def _support_ratio(supported: int, weak: int, claims: int) -> float:
    if claims <= 0:
        return 0.0
    return (supported + 0.5 * weak) / claims
'''
NEW = '''def _support_ratio(supported: int, weak: int, claims: int) -> float:
    if claims <= 0:
        return 0.0
    return (2 * supported + weak) / (2 * claims)
'''


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    path = Path(args.repo) / TARGET
    raw = path.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in raw else "\n"
    text = raw.replace("\r\n", "\n")
    count = text.count(OLD)
    if count != 1:
        raise SystemExit(f"anchor occurs {count} times in {path}, expected 1")
    out = text.replace(OLD, NEW, 1)
    if newline != "\n":
        out = out.replace("\n", newline)
    path.write_bytes(out.encode("utf-8"))
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
