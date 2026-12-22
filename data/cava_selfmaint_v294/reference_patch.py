"""Reference fix for teacher_verification._min_support huge-int overflow.

Target: src/atomzero/teacher_verification.py:_min_support (base line 106).
float(value) raises OverflowError for Python ints outside the float range
(such as 10**400) instead of the documented ValueError for values outside
[0, 1]. Catch OverflowError and raise the same ValueError message.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("min_support must be a number between 0 and 1")
    number = float(value)
'''

NEW_BLOCK = '''    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("min_support must be a number between 0 and 1")
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError(
            "min_support must be a number between 0 and 1") from exc
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/teacher_verification.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _min_support float conversion")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _min_support float conversion")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("teacher_verification._min_support overflow fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
