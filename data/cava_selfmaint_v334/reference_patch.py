"""Reference fix for contradictions._number_value leading-zero decimals.

Target: src/atomzero/contradictions.py:_number_value lines 169:182.
_number_value treated any dot/comma followed by exactly three digits as a
thousands separator, even when the first group started with 0 (for example
``0.125`` became ``125`` and ``0,125`` became ``125``). Decimal values with
three fractional digits were therefore scaled by 1000, and measures such as
``0.500 kg`` became 500000 grams instead of 500 grams. The fix requires a
non-zero leading group for thousands grouping and only treats dot-grouped
numbers as thousands when a decimal comma follows.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    value = raw
    if re.fullmatch(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?", value):
        value = value.replace(",", "")
    elif re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", value):
        value = value.replace(".", "").replace(",", ".")
    else:
        value = value.replace(",", ".")
    try:
        number = Decimal(value)
    except InvalidOperation:
        return None
    if scale:
        number *= SCALES[scale.lower()]
    return number
'''

NEW_BLOCK = r'''    value = raw
    if re.fullmatch(r"[1-9]\d{0,2}(?:,\d{3})+(?:\.\d+)?", value):
        value = value.replace(",", "")
    elif re.fullmatch(r"[1-9]\d{0,2}(?:\.\d{3})+,\d+", value):
        value = value.replace(".", "").replace(",", ".")
    else:
        value = value.replace(",", ".")
    try:
        number = Decimal(value)
    except InvalidOperation:
        return None
    if scale:
        number *= SCALES[scale.lower()]
    return number
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/contradictions.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: _number_value count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("contradictions._number_value leading-zero decimal fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
