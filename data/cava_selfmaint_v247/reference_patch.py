"""Reference fix for JEPAReranker.rerank nested hit aliasing.

Target: src/atomzero/jepa_rerank.py:JEPAReranker.rerank
(lines 131:134 at HEAD f360f3f1).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        output = []
        for index in order:
            item = dict(hits[index])
            item["jepa_score"] = float(scores[index])
'''

NEW_BLOCK = '''        from copy import deepcopy

        output = []
        for index in order:
            item = deepcopy(hits[index])
            item["jepa_score"] = float(scores[index])
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/jepa_rerank.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: jepa_rerank hit copy")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: jepa_rerank hit copy")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("jepa_rerank nested hit copy fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
