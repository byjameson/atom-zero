"""Reference fix for list_items counting only one "and" in the last part."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    if len(pieces) == 2 and words(pieces[0]) and words(pieces[1]):
        parts = parts[:-1] + pieces
"""

NEW = """    expanded = []
    for part in parts:
        pieces = [piece for piece in re.split(
            r"\\band\\b", part, flags=re.IGNORECASE) if words(piece)]
        expanded.extend(pieces if len(pieces) > 1 else [part])
    parts = expanded
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/instruction_check.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: list_items and split")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: list_items and split")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("instruction_check_list_items_multiple_and reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
