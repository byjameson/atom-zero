"""Reference fix for prepared extract_relations limit."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """        limit = max(1, min(int(limit), 500))
"""

NEW = """        limit = max(1, min(int(limit), 5000))
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/relations.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: extract_relations limit clamp")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: extract_relations limit clamp")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("relations_extract_relations_limit reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
