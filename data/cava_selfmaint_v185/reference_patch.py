"""Reference fix for scanning long sources in extract_relations."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    items = None
    if source and hasattr(docs, "source_evidence"):
        try:
            items = docs.source_evidence(source, limit=50)["data"]
        except Exception:
            items = None
    for item in (items if items is not None else docs.chunks(5000)):
'''

NEW_BLOCK = '''    items = None
    if source and hasattr(docs, "source_evidence"):
        try:
            items = list(docs.source_evidence(source, limit=50)["data"])
        except Exception:
            items = None
    if source and items is not None and hasattr(docs, "chunks"):
        try:
            extra = [row for row in docs.chunks(5000)
                     if str(row.get("source", "")) == source]
        except Exception:
            extra = []
        seen = {
            (str(row.get("source", "")), row.get("page"),
             row.get("section", ""), str(row.get("chunk", "")))
            for row in items
        }
        for row in extra:
            key = (str(row.get("source", "")), row.get("page"),
                   row.get("section", ""), str(row.get("chunk", "")))
            if key not in seen:
                seen.add(key)
                items.append(row)
    for item in (items if items is not None else docs.chunks(5000)):
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/relations.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: extract_relations scan header")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: extract_relations scan header")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("relations_long_source_scan reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
