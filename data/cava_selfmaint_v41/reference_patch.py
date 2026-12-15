"""Reference fix for the v41 briefing-view aliasing issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OVERDUE_OLD = '''    tasks = _open_tasks(session_data)
    if tag != "all":
        tasks = [task for task in tasks if tag in _task_tags(task)]
    today = _today_from_now(now)
    overdue = sort_tasks(
'''
OVERDUE_NEW = OVERDUE_OLD.replace(
    "    tasks = _open_tasks(session_data)\n",
    "    tasks = json.loads(json.dumps(_open_tasks(session_data)))\n", 1)

SOON_OLD = '''    tasks = _open_tasks(session_data)
    if tag != "all":
        tasks = [task for task in tasks if tag in _task_tags(task)]
    due = sort_tasks(
'''
SOON_NEW = SOON_OLD.replace(
    "    tasks = _open_tasks(session_data)\n",
    "    tasks = json.loads(json.dumps(_open_tasks(session_data)))\n", 1)

SEARCH_OLD = '''    matches = sort_tasks(search_tasks(
        session_data, query, status=status, due=due,
        priority=priority, tag=tag, today=today), sort)
'''
SEARCH_NEW = '''    matches = json.loads(json.dumps(sort_tasks(search_tasks(
        session_data, query, status=status, due=due,
        priority=priority, tag=tag, today=today), sort)))
'''

REPLACEMENTS = (
    ("overdue_view", OVERDUE_OLD, OVERDUE_NEW),
    ("due_soon_view", SOON_OLD, SOON_NEW),
    ("task_search_view", SEARCH_OLD, SEARCH_NEW),
)


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "briefing.py"
    text = path.read_text(encoding="utf-8")
    for label, old, new in REPLACEMENTS:
        if old not in text:
            raise SystemExit(f"anchor not found: {label}")
        text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v41 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
