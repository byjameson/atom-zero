"""Reference fix for the v40 task_list_view aliasing issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = "    tasks = sort_tasks(tasks, sort)\n"
NEW = ("    tasks = [json.loads(json.dumps(task))\n"
       "             for task in sort_tasks(tasks, sort)]\n")


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "briefing.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: task_list_view sort_tasks")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v40 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
