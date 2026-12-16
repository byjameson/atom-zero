"""Reference fix for rename_task_tag mutating before it can fail."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """        task["tags"] = replaced
"""

NEW = """        try:
            int(task.get("id"))
        except (TypeError, ValueError):
            continue
        task["tags"] = replaced
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/briefing.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: rename tags assignment")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: rename tags assignment")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("briefing_rename_task_tag_atomicity reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
