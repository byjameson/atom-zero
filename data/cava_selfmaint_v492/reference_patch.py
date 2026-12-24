"""Reference patch 1: temporal.assess_validity rejects inverted windows."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/temporal.py"
OLD = (
    '    if valid_from is None and valid_until is None:\n'
    '        status = "undated"\n'
    '    elif valid_from is not None and moment < valid_from:\n'
    '        status = "not_yet"\n'
    '    elif valid_until is not None and moment > valid_until:\n'
    '        status = "expired"\n'
    '    else:\n'
    '        status = "valid"\n'
)
NEW = (
    '    if (valid_from is not None and valid_until is not None\n'
    '            and valid_until < valid_from):\n'
    '        raise ValueError("valid_until cannot be before valid_from")\n'
    + OLD
)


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
    if applied.count(NEW) != 1 or applied == text:
        raise SystemExit(f"verification failed for {path}")
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
