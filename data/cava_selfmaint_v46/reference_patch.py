"""Reference fix for the v46 record save-failure rollback issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '''            self.reports.insert(0, entry)
            self.reports = self.reports[:self.max_entries]
            self._save()
'''

NEW = '''            self.reports.insert(0, entry)
            self.reports = self.reports[:self.max_entries]
            try:
                self._save()
            except Exception:
                self._reload()
                raise
'''


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "weekly_reports.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: record save block")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v46 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
