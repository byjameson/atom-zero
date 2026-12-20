"""Reference fix for knowledge_gaps._clean_query non-string validation.

Target: src/atomzero/knowledge_gaps.py:_clean_query (top-level function),
complete function lines 29:37 at HEAD ea9c36a0 (product code unchanged since
6a91d711).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''def _clean_query(query: str) -> str:
    query = re.sub(r"\\s+", " ", str(query or "")).strip()
    if not query:
        raise KnowledgeGapError("query is required")
    if len(query) > 500:
        raise KnowledgeGapError("query is too long (max 500 chars)")
    if "\\x00" in query:
        raise KnowledgeGapError("query contains a NUL byte")
    return query
'''

NEW_BLOCK = '''def _clean_query(query: str) -> str:
    if not isinstance(query, str):
        raise KnowledgeGapError("query must be a string")
    query = re.sub(r"\\s+", " ", query).strip()
    if not query:
        raise KnowledgeGapError("query is required")
    if len(query) > 500:
        raise KnowledgeGapError("query is too long (max 500 chars)")
    if "\\x00" in query:
        raise KnowledgeGapError("query contains a NUL byte")
    return query
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/knowledge_gaps.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _clean_query")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _clean_query")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("knowledge_gaps _clean_query non-string fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
