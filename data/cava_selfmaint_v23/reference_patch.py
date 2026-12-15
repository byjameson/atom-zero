"""Reference fix for the v23 weekly-report task_counts aliasing issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '        counts = review.get("task_counts", {})\n'

NEW = '''        counts = (dict(review.get("task_counts", {}))
                  if isinstance(review.get("task_counts", {}), dict) else {})
'''


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "weekly_reports.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: record counts")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v23 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
