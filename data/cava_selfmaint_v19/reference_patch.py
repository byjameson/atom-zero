"""Reference fix for the v19 due-soon default-status issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '''    end = (date.fromisoformat(today) + timedelta(days=days)).isoformat()
    tasks = _open_tasks(session_data)
    if tag != "all":
'''

NEW = '''    end = (date.fromisoformat(today) + timedelta(days=days)).isoformat()
    data = session_data if isinstance(session_data, dict) else {}
    rows = data.get("tasks", [])
    tasks = ([task for task in rows
              if isinstance(task, dict)
              and str(task.get("status", "open") or "open") == "open"]
             if isinstance(rows, list) else [])
    if tag != "all":
'''


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "briefing.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: due_soon_view open pool")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v19 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
