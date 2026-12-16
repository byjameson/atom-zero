"""Reference fix for markdown() leaking UnicodeDecodeError."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """        try:
            return entry, path.read_text(encoding="utf-8-sig")
        except OSError as exc:
            raise WeeklyReportError(f"cannot read report: {exc}") from exc
"""

NEW = """        try:
            return entry, path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as exc:
            raise WeeklyReportError(f"cannot read report: {exc}") from exc
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/weekly_reports.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: markdown read")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: markdown read")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("weekly_reports_markdown_non_utf8 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
