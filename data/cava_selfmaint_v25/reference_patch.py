"""Reference fix for the v25 rerank_hits early-return aliasing issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '''    if not terms or not hits:
        return hits[:k]
'''

NEW = '''    if not terms or not hits:
        return [dict(hit) for hit in hits[:k]]
'''


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "doc_memory.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: rerank_hits early return")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v25 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
