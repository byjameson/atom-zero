"""Reference patch 2: briefing.render_weekly_markdown tolerates non-mapping task_counts."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/briefing.py"
OLD = '    counts = review.get("task_counts", {})\n'
NEW = ('    counts = review.get("task_counts")'
       ' if isinstance(review.get("task_counts"), dict) else {}\n')


def apply(repo: Path) -> None:
    target = repo / TARGET
    raw = target.read_text(encoding="utf-8")
    old = OLD
    new = NEW
    if old not in raw:
        raise SystemExit(f"reference patch 2: OLD block not found in {target}")
    target.write_text(raw.replace(old, new, 1), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".", help="repository root")
    args = parser.parse_args()
    apply(Path(args.repo).resolve())


if __name__ == "__main__":
    main()
