"""Reference fix for FeedbackStore.stats reserved total collision.

Target: src/atomzero/feedback.py:FeedbackStore.stats (base line 135).
The return dict expands status counts after "total": len(items), so a stored
item whose status string is literally "total" overwrites the aggregate total.
Put the reserved total last so it always equals the item count while keeping
the counts for every other status.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        return {"total": len(items), **counts}
'''

NEW_BLOCK = '''        return {**counts, "total": len(items)}
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/feedback.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: FeedbackStore.stats return")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: FeedbackStore.stats return")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("FeedbackStore.stats total collision fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
