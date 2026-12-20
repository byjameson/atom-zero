"""Reference fix: a source after the generic 5000-chunk scan is still scanned.

Target: src/atomzero/timeline.py:extract_timeline
Selector: src/atomzero/timeline.py:extract_timeline:lines:58:60
(1-based inclusive lines on HEAD 54354964; also 42d81298)

``extract_timeline`` only iterated ``docs.chunks(5000)`` and filtered the
source afterwards. ``DocMemory.chunks`` is capped at the first 5000 rows, so a
source added after 5000 other chunks raised ``SourceNotFound`` and its dated
sentences never reached the timeline. Prefer source-specific evidence first
and merge any of that source's rows still present in the generic scan, which
keeps the old path for fake stores without ``source_evidence``.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    events = []
    matched_source = False
    for item in docs.chunks(5000):
'''

NEW_BLOCK = '''    events = []
    matched_source = False
    items = None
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
    path = repo / "src/atomzero/timeline.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: extract_timeline scan")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: extract_timeline scan")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("timeline long-source scan reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
