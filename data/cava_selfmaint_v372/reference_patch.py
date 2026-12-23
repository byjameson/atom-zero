"""Reference patch 1: handle OverflowError for non-finite task IDs in sort_tasks."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/briefing.py"
OLD = '''        try:
            task_id = int(task.get("id", 0))
        except (TypeError, ValueError):
            task_id = 0
'''
NEW = '''        try:
            task_id = int(task.get("id", 0))
        except (TypeError, ValueError, OverflowError):
            task_id = 0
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
