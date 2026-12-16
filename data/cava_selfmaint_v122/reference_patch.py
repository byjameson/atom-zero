"""Reference fix for atomic failure in briefing delete_task_tag."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    for task in tasks:
        if not isinstance(task, dict):
            continue
        tags = _task_tags(task)
        if tag not in tags:
            continue
        if str(task.get("status", "open")) == "done":
            affected_done += 1
        else:
            affected_open += 1
        try:
            task_id = int(task.get("id"))
        except (TypeError, ValueError):
            task_id = None
        if task_id is not None:
            snapshot.append({"id": task_id, "tags": list(tags)})
        kept = []
        for item in tags:
            if item == tag or item in kept:
                continue
            kept.append(item)
        task["tags"] = kept
        task["tag_removed"] = stamp
        if task_id is not None:
            updated.append(task_id)
"""

NEW = """    planned = []
    for task in tasks:
        if not isinstance(task, dict):
            continue
        tags = _task_tags(task)
        if tag not in tags:
            continue
        if str(task.get("status", "open")) == "done":
            affected_done += 1
        else:
            affected_open += 1
        try:
            task_id = int(task.get("id"))
        except (TypeError, ValueError):
            task_id = None
        if task_id is not None:
            snapshot.append({"id": task_id, "tags": list(tags)})
        kept = []
        for item in tags:
            if item == tag or item in kept:
                continue
            kept.append(item)
        planned.append((task, kept))
        if task_id is not None:
            updated.append(task_id)
    if not updated:
        raise ValueError(f"tag '{tag}' is not used")
    for task, kept in planned:
        task["tags"] = kept
        task["tag_removed"] = stamp
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/briefing.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: delete_task_tag mutation loop")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: delete_task_tag mutation loop")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("briefing_delete_tag_atomic_failure reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
