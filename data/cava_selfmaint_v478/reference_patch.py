"""Reference patch 3: ml_safety ModerationHead._embed validation."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/ml_safety.py"
OLD = """        vector = self._encoder.embed([str(text)])[0]
        if hasattr(vector, "tolist"):
            vector = vector.tolist()
        return [float(value) for value in vector]
"""
NEW = """        try:
            vector = self._encoder.embed([str(text)])[0]
            if hasattr(vector, "tolist"):
                vector = vector.tolist()
            values = [float(value) for value in vector]
        except (TypeError, ValueError, OverflowError, IndexError) as exc:
            raise ModerationModelError(
                f"invalid embedding vector: {exc}") from exc
        if not values or any(not math.isfinite(value) for value in values):
            raise ModerationModelError("embedding values must be finite")
        return values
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
