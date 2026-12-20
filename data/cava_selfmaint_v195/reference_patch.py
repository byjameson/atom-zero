"""Reference fix: apply the document kind filter before the FTS candidate limit.

Target: src/atomzero/doc_memory.py:DocMemory.search
Selector: src/atomzero/doc_memory.py:DocMemory.search:lines:1647:1650
(1-based inclusive lines on HEAD 54354964; also 42d81298)

The class method only pushed the ``doc_meta.kind`` filter into SQL for kinds
other than ``document``. With ``kind="document"`` the FTS query returned the
first ``candidates`` rows (all teacher notes, when they outrank the document),
and the post-filter then removed them, so an existing document was never
returned. Fix: filter every explicit kind in SQL, while treating sources
without a doc_meta row as legacy documents (matching the existing
``test_legacy_doc_is_kind_document`` contract).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_STATEMENTS = '''        if kind and kind != "document":
            clauses.append(
                "source IN (SELECT source FROM doc_meta WHERE kind = ?)")
            params.append(kind)
'''

NEW_STATEMENTS = '''        if kind:
            if kind == "document":
                clauses.append(
                    "(source IN (SELECT source FROM doc_meta WHERE kind = ?)"
                    " OR source NOT IN (SELECT source FROM doc_meta))")
            else:
                clauses.append(
                    "source IN (SELECT source FROM doc_meta WHERE kind = ?)")
            params.append(kind)
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/doc_memory.py"
    text = path.read_text(encoding="utf-8")
    if OLD_STATEMENTS not in text:
        raise SystemExit("anchor not found: DocMemory.search kind filter")
    if text.count(OLD_STATEMENTS) != 1:
        raise SystemExit("anchor not unique: DocMemory.search kind filter")
    path.write_text(text.replace(OLD_STATEMENTS, NEW_STATEMENTS, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("doc_memory search document-kind reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
