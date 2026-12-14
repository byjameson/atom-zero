"""Reference fix for the v12 legacy document kind filter."""
from __future__ import annotations

import argparse
from pathlib import Path


def _replace(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise SystemExit(f"anchor not found: {label}")
    return text.replace(old, new, 1)


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "doc_memory.py"
    text = path.read_text(encoding="utf-8")
    old = '''        if kind:
            clauses.append(
                "source IN (SELECT source FROM doc_meta WHERE kind = ?)")
            params.append(kind)
'''
    new = '''        if kind and kind != "document":
            clauses.append(
                "source IN (SELECT source FROM doc_meta WHERE kind = ?)")
            params.append(kind)
'''
    text = _replace(text, old, new, "kind filter")
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v12 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
