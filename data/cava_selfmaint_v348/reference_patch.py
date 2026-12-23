"""Reference fix for knowledge_graph._entity_in_chunk case handling.

Target: src/atomzero/knowledge_graph.py:_entity_in_chunk lines 256:260.
The helper lowercased the chunk before matching but inserted the needle
verbatim, so an uppercase or mixed-case needle never matched its own word.
Lowercase the needle as well (and coerce it to str for safety) while keeping
the whole-word boundary regex.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    if not needle:
        return False
    return re.search(
        r"(?<!\w)" + re.escape(needle) + r"(?!\w)",
        str(chunk).lower()) is not None
'''

NEW_BLOCK = r'''    if not needle:
        return False
    return re.search(
        r"(?<!\w)" + re.escape(str(needle).lower()) + r"(?!\w)",
        str(chunk).lower()) is not None
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/knowledge_graph.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: knowledge_graph._entity_in_chunk count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("knowledge_graph._entity_in_chunk case fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
