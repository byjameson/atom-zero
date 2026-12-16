"""Reference fix for prepared format_router opener word-boundary."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    if text.lower().startswith(word.lower()):
        return text
"""

NEW = r'''    if re.match(rf"{re.escape(word)}(?![\w'])", text, re.IGNORECASE):
        return text
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/format_router.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: format_router opener prefix check")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: format_router opener prefix check")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("format_router_opener_word_boundary reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
