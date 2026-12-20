"""Reference fix for ConversationMemory lexical search no-match fallback.

Target: src/atomzero/conversation_memory.py:ConversationMemory.search,
complete try/if/elif statement block on 1-based lines 455:481 at HEAD 2f7a4c05.

The FTS5 query catches ``sqlite3.OperationalError`` by setting ``rows = []``,
then the ``elif not rows:`` branch treats every empty FTS result as an FTS
failure and loads the latest records from the session.  A lexical search for
a word that matches nothing therefore returns unrelated recent records (and
``context()`` lists them as RELEVANT).  Track the FTS failure separately so the
latest-record fallback only runs for ``sqlite3.OperationalError`` and a working
FTS query with zero matches returns ``[]``.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        try:
            rows = self.db.execute(
                "SELECT r.* FROM records_fts JOIN records r"
                " ON r.id=records_fts.record_id"
                " WHERE records_fts MATCH ? AND r.session_id=?"
                " ORDER BY bm25(records_fts) LIMIT ?",
                (match, session_id, pool)).fetchall()
        except sqlite3.OperationalError:
            rows = []
        if mode in ("hybrid", "neural"):
            seen = {row["id"] for row in rows}
            extra = self.db.execute(
                "SELECT * FROM records WHERE session_id=?"
                " ORDER BY valid_from DESC, rowid DESC LIMIT ?",
                (session_id, pool)).fetchall()
            rows = list(rows) + [row for row in extra
                                 if row["id"] not in seen]
            if mode == "hybrid":
                rows = self._hybrid_rerank(query, rows, limit)
            else:
                rows = self._neural_rerank(
                    query, rows, limit, self._get_neural_embedder())
        elif not rows:
            rows = self.db.execute(
                "SELECT * FROM records WHERE session_id=? "
                "ORDER BY valid_from DESC, rowid DESC"
                " LIMIT ?", (session_id, limit)).fetchall()
'''

NEW_BLOCK = '''        fts_failed = False
        try:
            rows = self.db.execute(
                "SELECT r.* FROM records_fts JOIN records r"
                " ON r.id=records_fts.record_id"
                " WHERE records_fts MATCH ? AND r.session_id=?"
                " ORDER BY bm25(records_fts) LIMIT ?",
                (match, session_id, pool)).fetchall()
        except sqlite3.OperationalError:
            rows = []
            fts_failed = True
        if mode in ("hybrid", "neural"):
            seen = {row["id"] for row in rows}
            extra = self.db.execute(
                "SELECT * FROM records WHERE session_id=?"
                " ORDER BY valid_from DESC, rowid DESC LIMIT ?",
                (session_id, pool)).fetchall()
            rows = list(rows) + [row for row in extra
                                 if row["id"] not in seen]
            if mode == "hybrid":
                rows = self._hybrid_rerank(query, rows, limit)
            else:
                rows = self._neural_rerank(
                    query, rows, limit, self._get_neural_embedder())
        elif not rows and fts_failed:
            rows = self.db.execute(
                "SELECT * FROM records WHERE session_id=? "
                "ORDER BY valid_from DESC, rowid DESC"
                " LIMIT ?", (session_id, limit)).fetchall()
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/conversation_memory.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: ConversationMemory.search fallback")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: ConversationMemory.search fallback")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("conversation_memory lexical no-match fallback reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
