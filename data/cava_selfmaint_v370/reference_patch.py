"""Reference patch 3: ignore malformed persisted IDs/counters in execute_plan."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/tool_planner.py"
OLD = '''    for task in tasks:
        try:
            known_ids.add(int(task.get("id")))
        except (AttributeError, TypeError, ValueError):
            continue
    try:
        next_id = (int(human_data.get("next_task", 0))
                   if isinstance(human_data, dict) else None)
    except (TypeError, ValueError):
        next_id = None
'''
NEW = '''    for task in tasks:
        try:
            known_ids.add(int(task.get("id")))
        except (AttributeError, OverflowError, TypeError, ValueError):
            continue
    try:
        next_id = (int(human_data.get("next_task", 0))
                   if isinstance(human_data, dict) else None)
    except (OverflowError, TypeError, ValueError):
        next_id = None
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
