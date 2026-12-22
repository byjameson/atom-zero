"""Reference fix for KnowledgeGapStore.stats reserved 'total' collision.

Target: src/atomzero/knowledge_gaps.py:KnowledgeGapStore.stats lines 145:149.
stats() builds {"total": sum(counts.values()), **counts}. The status counts are
expanded after the aggregate total, so a persisted gap whose status string is
literally "total" overwrites the reserved aggregate total field. Put the
reserved total last so it always equals the item count while keeping every
other status count.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''        counts: dict[str, int] = {}
        for item in self.list():
            status = str(item.get("status", "unknown"))
            counts[status] = counts.get(status, 0) + 1
        return {"total": sum(counts.values()), **counts}
'''

NEW_BLOCK = r'''        counts: dict[str, int] = {}
        for item in self.list():
            status = str(item.get("status", "unknown"))
            counts[status] = counts.get(status, 0) + 1
        return {**counts, "total": sum(counts.values())}
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/knowledge_gaps.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: KnowledgeGapStore.stats count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("KnowledgeGapStore.stats total collision fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
