"""Reference patch 1: undo_delete_task_tag ignores non-finite ids."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/briefing.py"
OLD = """    by_id = {}
    for task in tasks:
        if not isinstance(task, dict):
            continue
        try:
            by_id[int(task.get("id"))] = task
        except (TypeError, ValueError):
            continue
    restored = []
    already = []
    skipped = []
    stamp = time.strftime("%Y-%m-%dT%H:%M:%S")
    for entry in record.get("tasks", []):
        if not isinstance(entry, dict):
            continue
        try:
            task_id = int(entry.get("id"))
        except (TypeError, ValueError):
            continue
"""
NEW = """    by_id = {}
    for task in tasks:
        if not isinstance(task, dict):
            continue
        try:
            by_id[int(task.get("id"))] = task
        except (TypeError, ValueError, OverflowError):
            continue
    restored = []
    already = []
    skipped = []
    stamp = time.strftime("%Y-%m-%dT%H:%M:%S")
    for entry in record.get("tasks", []):
        if not isinstance(entry, dict):
            continue
        try:
            task_id = int(entry.get("id"))
        except (TypeError, ValueError, OverflowError):
            continue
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
