"""Reference fix for prepared contradictions calendar-date validation."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """            if not (1 <= month <= 12 and 1 <= day <= 31
                    and 1000 <= year <= 2999):
                continue
"""

NEW = """            if not (1 <= month <= 12 and 1000 <= year <= 2999):
                continue
            try:
                from datetime import date as _date
                _date(year, month, day)
            except ValueError:
                continue
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/contradictions.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: date_matches calendar validation")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: date_matches calendar validation")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("contradictions_calendar_date_validation reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
