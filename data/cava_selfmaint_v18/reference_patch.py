"""Reference fix for the v18 task-list overdue default-status issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '''    if due == "overdue":
        tasks = [task for task in tasks
                 if task.get("status") == "open"
                 and str(task.get("due", "") or "").strip()
                 and str(task["due"]) < today]
'''

NEW = '''    if due == "overdue":
        tasks = [task for task in tasks
                 if str(task.get("status", "open") or "open") == "open"
                 and str(task.get("due", "") or "").strip()
                 and str(task["due"]) < today]
'''


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "briefing.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: task_list_view overdue filter")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v18 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
