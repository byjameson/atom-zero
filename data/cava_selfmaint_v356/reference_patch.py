"""Reference patch 1: answerability._normalize_profile prevalence overflow."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/answerability.py"
OLD = '''            try:
                number = float(value)
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"answerability prevalence {key!r} must be a number"
                ) from exc
'''
NEW = '''            try:
                number = float(value)
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError(
                    f"answerability prevalence {key!r} must be a number"
                ) from exc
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
