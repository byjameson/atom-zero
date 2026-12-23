"""Reference fix for briefing._task_overdue status normalization.

Target: src/atomzero/briefing.py:_task_overdue lines 257:259.
_task_overdue used task.get("status", "open") == "open", so an explicit null
or empty status was treated as not open, while _open_tasks, task_list_view,
search_tasks and build_briefing all normalize missing/null/empty status to
"open" via str(task.get("status", "open") or "open"). Normalize the status in
_task_overdue the same way so CSV/Markdown overdue flags match the task-list
view.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    due = str(task.get("due", "") or "").strip()
    return (task.get("status", "open") == "open"
            and bool(due) and due < today)
'''

NEW_BLOCK = r'''    due = str(task.get("due", "") or "").strip()
    status = str(task.get("status", "open") or "open")
    return (status == "open" and bool(due) and due < today)
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/briefing.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: briefing._task_overdue count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("briefing._task_overdue status normalization fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
