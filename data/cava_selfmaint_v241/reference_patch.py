"""Reference fix for doctor.check_docs_index non-mutating validation.

Target: src/atomzero/doctor.py:check_docs_index (lines 146:160 at HEAD 251830f1).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    try:
        from atomzero.doc_memory import DocMemory

        memory = DocMemory(path)
        try:
            result = memory.integrity()
        finally:
            memory.close()
    except Exception as exc:
        return Check(
            "docs-index",
            "fail",
            f"could not open {path}: {exc}",
            "check file permissions or move/rebuild the index",
        )
'''

NEW_BLOCK = '''    import sqlite3

    required_tables = {"docs", "doc_meta", "doc_chunk_meta", "doc_vectors"}
    try:
        probe = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
        try:
            tables = {row[0] for row in probe.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'")}
        finally:
            probe.close()
    except sqlite3.Error as exc:
        return Check(
            "docs-index",
            "fail",
            f"could not open {path}: {exc}",
            "check file permissions or move/rebuild the index",
        )
    if not required_tables.issubset(tables):
        return Check(
            "docs-index",
            "fail",
            f"{path} is not a valid Atom Zero document index",
            "run `atomzero-docs doctor --db <path>` for details",
        )
    try:
        from atomzero.doc_memory import DocMemory

        memory = DocMemory(path)
        try:
            result = memory.integrity()
        finally:
            memory.close()
    except Exception as exc:
        return Check(
            "docs-index",
            "fail",
            f"could not open {path}: {exc}",
            "check file permissions or move/rebuild the index",
        )
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/doctor.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: doctor check_docs_index open block")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: doctor check_docs_index open block")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("doctor check_docs_index read-only preflight fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
