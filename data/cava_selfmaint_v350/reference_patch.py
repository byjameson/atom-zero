"""Reference fix for relations._is_abbreviation_end single-letter initials.

Target: src/atomzero/relations.py:_is_abbreviation_end lines 73:79.
The dotted-acronym regex required at least one "letter." pair inside the
captured token, so a single-letter initial such as "J." was not treated as an
abbreviation end. Accept a one-letter ASCII token as an abbreviation end while
keeping known abbreviations, dotted acronyms and ordinary words unchanged.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    if word.lower() in _ABBREVIATIONS:
        return True
    return bool(re.fullmatch(r"(?:[A-Za-z]\.)+[A-Za-z]?", word))
'''

NEW_BLOCK = r'''    if word.lower() in _ABBREVIATIONS:
        return True
    if len(word) == 1 and word.isalpha():
        return True
    return bool(re.fullmatch(r"(?:[A-Za-z]\.)+[A-Za-z]?", word))
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/relations.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: relations._is_abbreviation_end count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("relations._is_abbreviation_end single-letter initial fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
