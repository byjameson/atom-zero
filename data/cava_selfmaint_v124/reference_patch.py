"""Reference fix for the malformed parts-each arithmetic regex."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = r"""    for pattern in (
        r"\b(\d+)\s*(?:x|×|\*)\s*(\d+)\b",
        r"\b(\d+)\s+(?:times|multiplied\s+by)\s+(\d+)\b",
        r"\bmultiply\s+(\d+)\s+by\s+(\d+)\b",
        r"\b(\d+)\s+by\s+(\d+)\b",
        r"\bproduct\s+of\s+(\d+)\s+and\s+(\d+)\b",
        r"\b(?:find|compute|calculate|work\s+out)\s+the\s+product\s+of\s+"
        r"(\d+)\s+and\s+(\d+)\b",
        r"\b(\d+)\s+groups?\s+of\s+(\d+)\b",
        r"\b(\d+)\s+rows?\s+of\s+(\d+)\b",
        r"\b(\d+)\s+boxes?\s+of\s+(\d+)\b",
        r"\b(\d+)\s+units?\s+at\s+(\d+)\s+each\b",
        r"\b(\d+)\s+trays?\s+hold\s+(\d+)\s+parts?\b",
        r"\b(\d+)\s+parts?\s+each\b",
    ):
        match = re.search(pattern, low)
        if match:
            first, second = int(match.group(1)), int(match.group(2))
            return first * second
"""

NEW = r"""    for pattern in (
        r"\b(\d+)\s*(?:x|×|\*)\s*(\d+)\b",
        r"\b(\d+)\s+(?:times|multiplied\s+by)\s+(\d+)\b",
        r"\bmultiply\s+(\d+)\s+by\s+(\d+)\b",
        r"\b(\d+)\s+by\s+(\d+)\b",
        r"\bproduct\s+of\s+(\d+)\s+and\s+(\d+)\b",
        r"\b(?:find|compute|calculate|work\s+out)\s+the\s+product\s+of\s+"
        r"(\d+)\s+and\s+(\d+)\b",
        r"\b(\d+)\s+groups?\s+of\s+(\d+)\b",
        r"\b(\d+)\s+rows?\s+of\s+(\d+)\b",
        r"\b(\d+)\s+boxes?\s+of\s+(\d+)\b",
        r"\b(\d+)\s+units?\s+at\s+(\d+)\s+each\b",
        r"\b(\d+)\s+trays?\s+hold\s+(\d+)\s+parts?\b",
        r"\b(\d+)\s+trays?,?\s+(?:with\s+|and\s+|holding\s+)?(\d+)\s+parts?\s+each\b",
    ):
        match = re.search(pattern, low)
        if match:
            first, second = int(match.group(1)), int(match.group(2))
            return first * second
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/instruction_verifier.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: _arithmetic product frames")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: _arithmetic product frames")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("instruction_verifier_parts_each_regex reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
