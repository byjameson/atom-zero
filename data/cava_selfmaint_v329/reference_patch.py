"""Reference fix for ResearchQueue.stats reserved 'total' status collision.

Target: src/atomzero/research_queue.py:ResearchQueue.stats lines 207:212.
stats() built {"total": len(items), **counts}; a persisted queue item whose
status string is literally "total" overwrote the reserved aggregate total
field. Expanding the status counts first and writing "total" last (matching
FeedbackStore.stats and KnowledgeGapStore.stats) keeps the aggregate correct.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''        items = self.list()
        counts: dict[str, int] = {}
        for item in items:
            status = str(item.get("status", "unknown"))
            counts[status] = counts.get(status, 0) + 1
        return {"total": len(items), **counts}
'''

NEW_BLOCK = r'''        items = self.list()
        counts: dict[str, int] = {}
        for item in items:
            status = str(item.get("status", "unknown"))
            counts[status] = counts.get(status, 0) + 1
        return {**counts, "total": len(items)}
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/research_queue.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: ResearchQueue.stats count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("research_queue.ResearchQueue.stats total collision fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
