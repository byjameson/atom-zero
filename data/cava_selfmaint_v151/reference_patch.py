"""Reference fix for entity_sources building connections from a short window."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    graph = build_graph(docs, limit_chunks=1000, max_entities=200)
"""

NEW = """    graph = build_graph(docs, limit_chunks=5000, max_entities=200)
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/knowledge_graph.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: entity_sources graph")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: entity_sources graph")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("knowledge_graph_connections_window reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
