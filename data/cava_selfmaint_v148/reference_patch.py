"""Reference fix for add_tag truncating after the duplicate check."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """        if tag not in tags:
            tags.append(str(tag)[:80])
            self.db.execute("UPDATE records SET tags=? WHERE id=?",
                            (json.dumps(tags), record_id))
            self._fts_replace(row["key"], row["value"], tags, record_id)
            self.db.commit()
"""

NEW = """        tag = str(tag)[:80]
        if tag not in tags:
            tags.append(tag)
            self.db.execute("UPDATE records SET tags=? WHERE id=?",
                            (json.dumps(tags), record_id))
            self._fts_replace(row["key"], row["value"], tags, record_id)
            self.db.commit()
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/conversation_memory.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: add_tag append")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: add_tag append")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("conversation_memory_tag_truncation reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
