"""Reference patch 4: validate NeuralReranker batch_size/max_length bounds."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/neural_embedder.py"
OLD = '''        self.batch_size = max(1, int(batch_size))
        self.max_length = max(32, min(int(max_length), 512))
'''
NEW = '''        if isinstance(batch_size, bool) or isinstance(max_length, bool):
            raise ValueError("batch_size and max_length must be integers")
        try:
            self.batch_size = max(1, int(batch_size))
            self.max_length = max(32, min(int(max_length), 512))
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(
                "batch_size and max_length must be integers") from exc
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
