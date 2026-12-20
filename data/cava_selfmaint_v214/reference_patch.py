"""Reference fix for curiosity.propose_from_gaps non-positive limit handling.

Target: src/atomzero/curiosity.py:propose_from_gaps (top-level function),
selected line 27 at HEAD 6aa52237 (product code unchanged since 6a91d711).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        limit = max(1, min(int(limit), 10))
'''

NEW_BLOCK = '''        limit = int(limit)
        limit = max(0, min(limit, 10))
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/curiosity.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: propose_from_gaps limit")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: propose_from_gaps limit")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("curiosity propose_from_gaps non-positive limit fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
