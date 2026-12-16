"""Reference fix for extract_pairs rejecting bracket asides."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    if blocks:
        raise ValueError(
            "no key=value or key: value pairs found inside brackets")
"""

NEW = """    if blocks and not _looks_like_pairs(text):
        raise ValueError(
            "no key=value or key: value pairs found inside brackets")
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/copy_tool.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: bracket fallback")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: bracket fallback")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("copy_tool_extract_bracket_aside reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
