"""Reference fix for the v37 ChatHuman task-update aliasing issue."""
from __future__ import annotations

import argparse
from pathlib import Path

PRIORITY_OLD = '''                task["prioritized"] = time.strftime("%Y-%m-%dT%H:%M:%S")
                self.save()
                return task
'''
PRIORITY_NEW = PRIORITY_OLD.replace("return task", "return copy.deepcopy(task)")

TAGS_OLD = '''                task["tagged"] = time.strftime("%Y-%m-%dT%H:%M:%S")
                self.save()
                return task
'''
TAGS_NEW = TAGS_OLD.replace("return task", "return copy.deepcopy(task)")

DUE_OLD = '''                task["rescheduled"] = time.strftime("%Y-%m-%dT%H:%M:%S")
                self.save()
                return task
'''
DUE_NEW = DUE_OLD.replace("return task", "return copy.deepcopy(task)")

REPLACEMENTS = (
    ("set_task_priority", PRIORITY_OLD, PRIORITY_NEW),
    ("set_task_tags", TAGS_OLD, TAGS_NEW),
    ("reschedule_task", DUE_OLD, DUE_NEW),
)


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "chat_human.py"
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
    print("v37 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
