"""Reference fix for prepared clean_question truncation."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    return text[:300]
"""

NEW = """    return text if len(text) <= 300 else text[:299].rstrip() + "?"
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/hungry.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: clean_question final return")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: clean_question final return")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("hungry_clean_question_question_mark reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
