"""Reference fix for WeeklyReportArchive.__init__ max_entries overflow.

Target: src/atomzero/weekly_reports.py:WeeklyReportArchive.__init__ lines
31-34. The constructor clamps max_entries inside try/except (TypeError,
ValueError), but int(float('inf')) and int(float('-inf')) raise OverflowError.
Catch OverflowError too so non-finite max_entries values use the documented
default of 50 like other invalid inputs.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        try:
            self.max_entries = max(1, min(int(max_entries), 500))
        except (TypeError, ValueError):
            self.max_entries = 50
'''

NEW_BLOCK = '''        try:
            self.max_entries = max(1, min(int(max_entries), 500))
        except (TypeError, ValueError, OverflowError):
            self.max_entries = 50
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/weekly_reports.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: __init__ max_entries clamp")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: __init__ max_entries clamp")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("WeeklyReportArchive.__init__ max_entries overflow fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
