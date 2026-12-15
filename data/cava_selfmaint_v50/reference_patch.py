"""Reference fix for the v50 WeeklyReportArchive.keep save-failure issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '''            kept, removed = self._keep_split(limit)
            if removed:
                self.reports = kept
                self._save()
            return len(removed)
'''

NEW = '''            kept, removed = self._keep_split(limit)
            if removed:
                self.reports = kept
                try:
                    self._save()
                except Exception:
                    self._reload()
                    raise
            return len(removed)
'''


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "weekly_reports.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: keep save block")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v50 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
