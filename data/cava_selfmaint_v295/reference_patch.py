"""Reference fix for numeric_router._amount huge dollar amount overflow.

Target: src/atomzero/numeric_router.py:_amount (base line 72).
Parse arbitrary-length dollar amounts with Decimal so finite huge values do not
become float infinity and crash _money/int(). Invalid amounts still raise
ValueError.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    return float(text.replace(",", ""))
'''

NEW_BLOCK = '''    from decimal import Decimal, InvalidOperation
    try:
        return Decimal(text.replace(",", ""))
    except InvalidOperation as exc:
        raise ValueError(f"invalid amount: {text!r}") from exc
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/numeric_router.py"
    text = path.read_text(encoding="utf-8-sig")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit(
            f"anchor not unique: numeric_router._amount count="
            f"{text.count(OLD_BLOCK)}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("numeric_router._amount exact decimal fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
