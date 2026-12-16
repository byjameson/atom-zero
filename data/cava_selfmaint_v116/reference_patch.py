"""Reference fix for prepared skill_tools date_offset overflow."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    result = base + timedelta(days=days + 7 * weeks)
"""

NEW = """    result = base + timedelta(days=max(-100000, min(100000, days + 7 * weeks)))
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/skill_tools.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: date_offset arithmetic assignment")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: date_offset arithmetic assignment")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("skill_tools_date_offset_overflow reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
