"""Reference fix for knowledge_graph.extract_entities Turkish case dedup.

Target: src/atomzero/knowledge_graph.py:extract_entities lines 71:80.
extract_entities de-duplicates entities with entity.lower(). Python's lower()
turns Turkish dotted capital I into "i" + combining dot, so "İstanbul" and
"Istanbul" (or "İSTANBUL") are not recognized as the same entity. The module
docstring promises stable, case-insensitive de-duplication and the repository
has turkish_lower for Turkish dotted/dotless I folding.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    # Stable, case-insensitive de-duplication.
    seen = set()
    result = []
    for entity in found:
        key = entity.lower()
        if key in seen:
            continue
        seen.add(key)
        result.append(entity)
    return result
'''

NEW_BLOCK = r'''    # Stable, case-insensitive de-duplication.
    from atomzero.morphology import turkish_lower
    seen = set()
    result = []
    for entity in found:
        key = turkish_lower(entity)
        if key in seen:
            continue
        seen.add(key)
        result.append(entity)
    return result
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/knowledge_graph.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: extract_entities count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("knowledge_graph.extract_entities turkish_lower dedup fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
