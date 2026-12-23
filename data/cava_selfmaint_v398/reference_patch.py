"""Reference patch 3: normalize null/empty status in briefing._task_list_label."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/briefing.py"
OLD = '''    suffix = ""
    if due:
        is_open = task.get("status", "open") == "open"
        overdue = ", overdue" if due < today and is_open else ""
        suffix = f" (due {due}{overdue})"
'''
NEW = '''    suffix = ""
    if due:
        is_open = str(task.get("status", "open") or "open") == "open"
        overdue = ", overdue" if due < today and is_open else ""
        suffix = f" (due {due}{overdue})"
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
    applied = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    if applied.count(NEW) != 1 or applied.count(OLD) != 0:
        raise SystemExit(f"verification failed for {path}")
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
