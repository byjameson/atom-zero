"""Reference patch 4: sigreg validates directions 2-D shape before early return."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/jepa.py"
OLD = """    if z.shape[0] < 2:
        return z.new_zeros(())
    if directions is None:
        directions = random_directions(z.shape[1]).to(z)
    elif directions.shape[1] != z.shape[1]:
        raise ValueError("directions must be (M, dim)")
"""
NEW = """    if directions is None:
        directions = random_directions(z.shape[1]).to(z)
    elif (not torch.is_tensor(directions) or directions.dim() != 2
          or directions.shape[1] != z.shape[1]):
        raise ValueError("directions must be (M, dim)")
    if z.shape[0] < 2:
        return z.new_zeros(())
"""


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
    applied = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    if applied.count(NEW) != 1 or applied.count(OLD) != 0:
        raise SystemExit(f"verification failed for {path}")
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
