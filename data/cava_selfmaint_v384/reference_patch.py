"""Reference patch 1: reject multiple arithmetic expressions in format_router._arith."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/format_router.py"
OLD = '''    match = None
    for candidate in _EXPR.finditer(text):
        left_value = int(candidate.group(1))
        right_value = int(candidate.group(3))
        if (candidate.group(2) == "-" and 1000 <= left_value <= 2999
                and 1000 <= right_value <= 2999):
            continue  # a year range, not a subtraction
        match = candidate
        break
    if match is None:
        return None
'''
NEW = '''    matches = []
    for candidate in _EXPR.finditer(text):
        left_value = int(candidate.group(1))
        right_value = int(candidate.group(3))
        if (candidate.group(2) == "-" and 1000 <= left_value <= 2999
                and 1000 <= right_value <= 2999):
            continue  # a year range, not a subtraction
        matches.append(candidate)
    if len(matches) != 1:
        return None
    match = matches[0]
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
