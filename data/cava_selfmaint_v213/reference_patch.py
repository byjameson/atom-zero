"""Reference fix for WeeklyReportArchive._load malformed entry rejection.

Target: src/atomzero/weekly_reports.py:WeeklyReportArchive._load (method),
last return line 54 at HEAD ea9c36a0 (product code unchanged since 6a91d711).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        return [item for item in data if isinstance(item, dict)]
'''

NEW_BLOCK = '''        if any(not isinstance(item, dict) for item in data):
            raise WeeklyReportError(
                "weekly report entries must be JSON objects")
        return data
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/weekly_reports.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: WeeklyReportArchive._load return")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: WeeklyReportArchive._load return")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("weekly_reports _load malformed entry rejection fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
