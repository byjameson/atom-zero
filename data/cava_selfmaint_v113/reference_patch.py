"""Reference fix for prepared entity_sources matched-chunk count."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    return {
        "entity": entity,
        "sources": sources,
        "connections": connections[:20],
        "matched_chunks": len(sources),
        "method": "literal entity match + chunk co-occurrence",
    }
"""

NEW = """    matched_chunks = 0
    for item in docs.chunks(5000):
        if needle in str(item.get("chunk", "")).lower():
            matched_chunks += 1
    return {
        "entity": entity,
        "sources": sources,
        "connections": connections[:20],
        "matched_chunks": matched_chunks,
        "method": "literal entity match + chunk co-occurrence",
    }
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/knowledge_graph.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: entity_sources return block")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: entity_sources return block")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("knowledge_graph_entity_sources_matched_chunks reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
