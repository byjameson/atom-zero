"""Reference fix for the v34 WeeklyReportArchive shallow-return issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_RECORD = """            self._save()
        return dict(entry)
"""

NEW_RECORD = """            self._save()
        return json.loads(json.dumps(entry))
"""

OLD_GET = """                if str(entry.get("id", "")) == report_id:
                    return dict(entry)
"""

NEW_GET = """                if str(entry.get("id", "")) == report_id:
                    return json.loads(json.dumps(entry))
"""


def _replace(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise SystemExit(f"anchor not found: {label}")
    return text.replace(old, new, 1)


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "weekly_reports.py"
    text = path.read_text(encoding="utf-8")
    text = _replace(text, OLD_RECORD, NEW_RECORD, "record return")
    text = _replace(text, OLD_GET, NEW_GET, "get return")
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v34 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
