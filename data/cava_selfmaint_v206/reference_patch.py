"""Reference fix for doc_memory.dedupe_hits stopword-only duplicates and limit=0.

Target: src/atomzero/doc_memory.py:dedupe_hits (top-level function),
complete loop region on 1-based lines 386:403 at HEAD 9d1c8dbb (or whole
function via --replace).

``dedupe_hits`` only checks duplicates when `_query_terms(chunk)` is non-empty.
Two identical stopword-only chunks therefore produce empty word sets and are
both kept even though they are literally identical.  It also appends a hit and
checks `len(selected) >= limit` afterwards, so `limit=0` (or a negative limit)
returns one hit instead of an empty list.  Suppress identical normalized chunks
when their word set is empty and honor `limit <= 0`, preserving near-duplicate
suppression, distinct chunks, and positive-limit behavior.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_FUNCTION = '''def dedupe_hits(hits: list[dict], limit: int | None = None,
                threshold: float = 0.82) -> list[dict]:
    """Suppress near-identical chunks while keeping the best-ranked one.

    Long PDFs often repeat the same sentence in a header/footer or on adjacent
    pages. Showing three copies is noise, not stronger evidence.
    """
    selected = []
    seen_sets: list[set[str]] = []
    for hit in hits:
        words = set(_query_terms(hit.get("chunk", "")))
        duplicate = False
        if words:
            for previous in seen_sets:
                union = words | previous
                if union and len(words & previous) / len(union) >= threshold:
                    duplicate = True
                    break
        if duplicate:
            continue
        selected.append(hit)
        seen_sets.append(words)
        if limit is not None and len(selected) >= limit:
            break
    return selected
'''

NEW_FUNCTION = '''def dedupe_hits(hits: list[dict], limit: int | None = None,
                threshold: float = 0.82) -> list[dict]:
    """Suppress near-identical chunks while keeping the best-ranked one.

    Long PDFs often repeat the same sentence in a header/footer or on adjacent
    pages. Showing three copies is noise, not stronger evidence.
    """
    if limit is not None and limit <= 0:
        return []
    selected = []
    seen_sets: list[set[str]] = []
    seen_empty: set[str] = set()
    for hit in hits:
        chunk = hit.get("chunk", "")
        words = set(_query_terms(chunk))
        key = re.sub(r"\\s+", " ", str(chunk or "")).strip().lower()
        duplicate = False
        if words:
            for previous in seen_sets:
                union = words | previous
                if union and len(words & previous) / len(union) >= threshold:
                    duplicate = True
                    break
        else:
            duplicate = key in seen_empty
        if duplicate:
            continue
        selected.append(hit)
        seen_sets.append(words)
        if not words:
            seen_empty.add(key)
        if limit is not None and len(selected) >= limit:
            break
    return selected
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/doc_memory.py"
    text = path.read_text(encoding="utf-8")
    if OLD_FUNCTION not in text:
        raise SystemExit("anchor not found: dedupe_hits")
    if text.count(OLD_FUNCTION) != 1:
        raise SystemExit("anchor not unique: dedupe_hits")
    path.write_text(text.replace(OLD_FUNCTION, NEW_FUNCTION, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("doc_memory dedupe_hits stopword/limit fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
