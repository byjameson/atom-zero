"""Reference fix for JEPAReranker lexical_weight validation.

Target: src/atomzero/jepa_rerank.py:JEPAReranker.__init__
(lines 35:42 at HEAD f360f3f1).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        if lexical_weight is not None and not 0.0 <= float(lexical_weight) <= 1.0:
            raise ValueError("lexical_weight must be in [0, 1]")
        self.embed = embed
        self.window_embed = window_embed
        self.title_view = bool(title_view)
        self.query_windows = bool(query_windows)
        self.lexical_weight = (None if lexical_weight is None
                               else float(lexical_weight))
'''

NEW_BLOCK = '''        if lexical_weight is not None:
            if (isinstance(lexical_weight, bool)
                    or not isinstance(lexical_weight, (int, float))
                    or not 0.0 <= float(lexical_weight) <= 1.0):
                raise ValueError("lexical_weight must be in [0, 1]")
        self.embed = embed
        self.window_embed = window_embed
        self.title_view = bool(title_view)
        self.query_windows = bool(query_windows)
        self.lexical_weight = (None if lexical_weight is None
                               else float(lexical_weight))
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/jepa_rerank.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: jepa_rerank lexical weight")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: jepa_rerank lexical weight")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("jepa_rerank lexical_weight validation fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
