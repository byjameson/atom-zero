"""Reference patch 2: normalize null/empty status in _task_due_label."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/briefing.py"
OLD = '''def _task_due_label(task: dict, today: str) -> str:
    due = str(task.get("due", "") or "").strip()
    if not due:
        return ""
    is_open = task.get("status", "open") == "open"
    marker = " [overdue]" if due < today and is_open else ""
    return f" (due {due}{marker})"
'''
NEW = '''def _task_due_label(task: dict, today: str) -> str:
    due = str(task.get("due", "") or "").strip()
    if not due:
        return ""
    is_open = str(task.get("status", "open") or "open") == "open"
    marker = " [overdue]" if due < today and is_open else ""
    return f" (due {due}{marker})"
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
