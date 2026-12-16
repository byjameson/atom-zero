"""Reference fix for the contains_all substring match."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """        missing = [item for item in check["words"]
                   if not any(form in low for form in _word_forms(item))]
"""

NEW = """        missing = [item for item in check["words"]
                   if not any(re.search(
                       r"(?<!\\w)" + re.escape(form) + r"(?!\\w)", low)
                       for form in _word_forms(item))]
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/instruction_check.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: contains_all missing statement")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: contains_all missing statement")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("instruction_check_contains_all_word_boundary reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
