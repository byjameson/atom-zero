"""Reference fix A: when add_record merges into an existing active record
for the same key, store the new value and refresh the FTS row instead of
silently keeping the old value.

Target: src/atomzero/conversation_memory.py:ConversationMemory.add_record
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '''            self.db.execute(
                "UPDATE records SET evidence=?, confidence=?, tags=? WHERE id=?",
                (json.dumps(ev), max(confidence, existing["confidence"]),
                 json.dumps(merged), existing["id"]))
            if added:
                self._fts_replace(existing["key"], existing["value"], merged,
                                  existing["id"])
'''

NEW = '''            self.db.execute(
                "UPDATE records SET value=?, evidence=?, confidence=?, tags=?"
                " WHERE id=?",
                (value, json.dumps(ev),
                 max(confidence, existing["confidence"]),
                 json.dumps(merged), existing["id"]))
            if added or value != existing["value"]:
                self._fts_replace(existing["key"], value, merged,
                                  existing["id"])
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/conversation_memory.py"
    text = path.read_text(encoding="utf-8")
    if text.count(OLD) != 1:
        raise SystemExit(
            f"anchor not unique ({text.count(OLD)} matches): add_record merge")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("conversation_memory add_record value-update fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
