"""Reference fix for the cava_selfmaint_v63 save-failure issue."""
from __future__ import annotations

import argparse
from pathlib import Path

PAIRS = [('            if counts["repaired"]:\n                self._save()\n            total = len(entries)\n', '            if counts["repaired"]:\n                try:\n                    self._save()\n                except Exception:\n                    self._reload()\n                    raise\n            total = len(entries)\n')]


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/weekly_reports.py'
    text = path.read_text(encoding="utf-8")
    for old, new in PAIRS:
        if old not in text:
            raise SystemExit("anchor not found: WeeklyReportArchive.repair")
        text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("cava_selfmaint_v63 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
