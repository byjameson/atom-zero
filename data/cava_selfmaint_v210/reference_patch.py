"""Reference fix for doc_memory.diverse_hits non-positive limit.

Target: src/atomzero/doc_memory.py:diverse_hits (top-level function),
complete function lines 352:376 at HEAD aef6c5be / 22666cfa.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    selected = []
    counts: dict[str, int] = {}
    seen: set[str] = set()
    for hit in hits:
'''

NEW_BLOCK = '''    if limit <= 0:
        return []
    selected = []
    counts: dict[str, int] = {}
    seen: set[str] = set()
    for hit in hits:
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/doc_memory.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: diverse_hits limit")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: diverse_hits limit")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("doc_memory diverse_hits non-positive limit fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
