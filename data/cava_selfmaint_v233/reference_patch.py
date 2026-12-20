"""Reference fix for context_budget.plan_hits positive integer bounds.

Target: src/atomzero/context_budget.py:plan_hits (top-level function),
selected lines 33:34 at HEAD 851c0474.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    max_chars = max(1, int(max_chars))
    max_items = max(1, int(max_items))
'''

NEW_BLOCK = '''    if (isinstance(max_chars, bool) or not isinstance(max_chars, int)
            or max_chars < 1):
        raise ValueError("max_chars must be a positive integer")
    if (isinstance(max_items, bool) or not isinstance(max_items, int)
            or max_items < 1):
        raise ValueError("max_items must be a positive integer")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/context_budget.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: plan_hits bounds")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: plan_hits bounds")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("context_budget plan_hits bounds fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
