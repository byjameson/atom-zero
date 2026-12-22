"""Reference fix for format_router._arith operand boundary matching.

Target: src/atomzero/format_router.py:_arith lines 71:75.
_EXPR has no operand boundaries, so _arith can match the suffix of a longer
integer or the fractional tail of a decimal and compute a wrong answer.
Reject a candidate whose matched span is adjacent to a digit or decimal point
on either side (while still allowing a sentence-ending period after the right
operand), then keep the existing longer-expression guard.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    if match is None:
        return None
    if re.match(r"\s*[*+\-/xX]", text[match.end():]):
        # A longer expression follows: do not answer only its prefix.
        return None
'''

NEW_BLOCK = r'''    if match is None:
        return None
    if (match.start() > 0
            and (text[match.start() - 1].isdigit()
                 or text[match.start() - 1] == ".")):
        return None
    if match.end() < len(text):
        tail = text[match.end():]
        if tail[0].isdigit() or (
                tail[0] == "." and len(tail) > 1 and tail[1].isdigit()):
            return None
    if re.match(r"\s*[*+\-/xX]", text[match.end():]):
        # A longer expression follows: do not answer only its prefix.
        return None
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/format_router.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: format_router._arith count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("format_router._arith operand boundary fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
