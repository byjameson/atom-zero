"""Reference fix for trend._load_ledger unicode line separators.

Target: src/atomzero/trend.py:_load_ledger (lines 29:30 at HEAD d04e576e).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    for number, line in enumerate(
            target.read_text(encoding="utf-8-sig").splitlines(), start=1):
'''

NEW_BLOCK = r'''    for number, line in enumerate(
            target.read_text(encoding="utf-8-sig").split("\n"), start=1):
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/trend.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: trend splitlines")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: trend splitlines")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("trend ledger line-splitting fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
