"""Reference fix for numeric_router._durations pure-hour handling.

Target: src/atomzero/numeric_router.py:_durations lines 37:39.
The module-level _DURATION_RE required a minutes component, so pure-hour
durations such as "2 hours", "2 hrs" and "2-hour" were never matched even
though _durations is documented to return every duration in minutes,
combining hours and minutes. Use a local combined regex inside _durations
that matches hours+minutes, minutes-only, or pure-hour forms, and prefer the
hours+minutes alternative first so a compound duration is not split into two
entries. Leave the module-level _DURATION_RE untouched.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    """Return every duration in minutes, combining hours and minutes."""
    return [int(match.group(1) or 0) * 60 + int(match.group(2))
            for match in _DURATION_RE.finditer(text)]
'''

NEW_BLOCK = r'''    """Return every duration in minutes, combining hours and minutes."""
    pattern = re.compile(
        r"(?:(\d{1,3})\s*(?:-|\s)?\s*(?:hours?|hrs?)\s*(?:and\s+)?)?"
        r"(\d{1,4})\s*(?:-|\s)?\s*(?:minutes?|mins?)\b"
        r"|(\d{1,3})\s*(?:-|\s)?\s*(?:hours?|hrs?)\b",
        re.IGNORECASE)
    values = []
    for match in pattern.finditer(text):
        if match.group(3) is not None:
            values.append(int(match.group(3)) * 60)
        else:
            values.append(int(match.group(1) or 0) * 60
                          + int(match.group(2)))
    return values
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/numeric_router.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: numeric_router._durations count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("numeric_router._durations pure-hour fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
