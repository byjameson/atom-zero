"""Reference fix: extract_claims scans source-specific evidence, not just the global cap.

Target: src/atomzero/contradictions.py:extract_claims (top-level function)
Selector: src/atomzero/contradictions.py:extract_claims:lines:333:336
(1-based inclusive lines on current HEAD d021c4ce / 7e307f08 / 46cf0922)

``extract_claims`` only filtered ``docs.chunks(5000)`` by source.  DocMemory
caps ``chunks`` at the first 5000 rows, so a source indexed after 5000 other
chunks raised ``ValueError: source not found`` even though the source exists.
Prefer ``docs.source_evidence(source, limit=50)`` first and merge any of that
source's rows still inside the generic scan, deduped by provenance, keeping
the old path for fake stores without ``source_evidence``.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    chunks = [item for item in docs.chunks(5000)
              if item.get("source") == source]
    if not chunks:
        raise ValueError(f"source not found: {source}")
'''

NEW_BLOCK = '''    chunks = None
    if hasattr(docs, "source_evidence"):
        try:
            chunks = list(docs.source_evidence(source, limit=50)["data"])
        except Exception:
            chunks = None
    if chunks is not None and hasattr(docs, "chunks"):
        try:
            extra = [item for item in docs.chunks(5000)
                     if item.get("source") == source]
        except Exception:
            extra = []
        seen = {
            (str(item.get("source", "")), item.get("page"),
             item.get("section", ""), str(item.get("chunk", "")))
            for item in chunks
        }
        for item in extra:
            key = (str(item.get("source", "")), item.get("page"),
                   item.get("section", ""), str(item.get("chunk", "")))
            if key not in seen:
                seen.add(key)
                chunks.append(item)
    if chunks is None:
        chunks = [item for item in docs.chunks(5000)
                  if item.get("source") == source]
    if not chunks:
        raise ValueError(f"source not found: {source}")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/contradictions.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: extract_claims scan")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: extract_claims scan")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("contradictions extract_claims long-source reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
