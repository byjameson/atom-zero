"""Reference fix for prepared Turkish stopword lowercasing."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    return [word for word in words
            if word.lower() not in TURKISH_STOPWORDS]
"""

NEW = """    return [word for word in words
            if turkish_lower(word) not in TURKISH_STOPWORDS]
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/morphology.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: strip_query_stopwords membership check")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: strip_query_stopwords membership check")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("morphology_turkish_stopwords_lower reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
