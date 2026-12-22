"""Reference fix for DocMemory.integrity leaving an open transaction/lock.

Target: src/atomzero/doc_memory.py:DocMemory.integrity (lines 2031-2105 at
current HEAD). The FTS5 integrity-check INSERT starts a write transaction that
is never committed or rolled back, leaving the connection in_transaction=True
and holding a write lock that blocks other connections. Wrap the check in a
savepoint and release it before returning.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''            fts_error = ""
            try:
                self.con.execute(
                    "INSERT INTO docs(docs) VALUES('integrity-check')")
            except sqlite3.DatabaseError as exc:
                fts_error = str(exc)
'''

NEW_BLOCK = '''            fts_error = ""
            try:
                self.con.execute("SAVEPOINT atomzero_integrity_check")
                try:
                    self.con.execute(
                        "INSERT INTO docs(docs) VALUES('integrity-check')")
                finally:
                    self.con.execute(
                        "ROLLBACK TO atomzero_integrity_check")
                    self.con.execute("RELEASE atomzero_integrity_check")
            except sqlite3.DatabaseError as exc:
                fts_error = str(exc)
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/doc_memory.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: DocMemory.integrity fts check")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: DocMemory.integrity fts check")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("DocMemory.integrity savepoint fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
