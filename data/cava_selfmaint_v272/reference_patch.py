"""Reference fix for knowledge_graph._clamp non-finite float bounds.

Target: src/atomzero/knowledge_graph.py:_clamp (lines 83-87).
The helper clamps build_graph/graph_path bounds and falls back to the default
for invalid values, catching TypeError/ValueError. A non-finite float such as
float("inf") raises OverflowError from int(value) instead, escaping
build_graph(limit_chunks/min_edge/max_entities=...). Treat OverflowError like
the other invalid numeric inputs so the defaults apply.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''def _clamp(value, low: int, high: int, default: int) -> int:
    try:
        return max(low, min(int(value), high))
    except (TypeError, ValueError):
        return default
'''

NEW_BLOCK = '''def _clamp(value, low: int, high: int, default: int) -> int:
    try:
        return max(low, min(int(value), high))
    except (TypeError, ValueError, OverflowError):
        return default
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/knowledge_graph.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: knowledge_graph _clamp")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: knowledge_graph _clamp")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("knowledge_graph _clamp non-finite bounds fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
