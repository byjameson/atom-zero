"""Reference fix for briefing.set_task_priority task ID overflow handling.

Target: src/atomzero/briefing.py:set_task_priority lines 733:740.
int(tid) raises OverflowError for non-finite floats such as float("inf") and
float("-inf"); the function only caught (TypeError, ValueError), so it leaked
OverflowError instead of raising the documented ValueError("task ID must be an
integer").
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    try:
        tid = int(tid)
    except (TypeError, ValueError) as exc:
        raise ValueError("task ID must be an integer") from exc
    priority = str(priority or "").strip().lower()
    if priority not in TASK_PRIORITIES:
        raise ValueError(
            "priority must be one of: " + ", ".join(TASK_PRIORITIES))
'''

NEW_BLOCK = r'''    try:
        tid = int(tid)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("task ID must be an integer") from exc
    priority = str(priority or "").strip().lower()
    if priority not in TASK_PRIORITIES:
        raise ValueError(
            "priority must be one of: " + ", ".join(TASK_PRIORITIES))
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/briefing.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: briefing.set_task_priority count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("briefing.set_task_priority overflow fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
