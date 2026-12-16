import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.conversation_memory import ConversationMemory


def test_long_tag_is_stored_once(tmp_path):
    mem = ConversationMemory(tmp_path / "memory.db")
    try:
        record_id = mem.add_record("s", "fact", "k", "v")
        tag = "x" * 100
        mem.add_tag(record_id, tag)
        mem.add_tag(record_id, tag)
        row = mem.db.execute(
            "SELECT tags FROM records WHERE id=?", (record_id,)).fetchone()
        assert json.loads(row["tags"]) == ["x" * 80]
    finally:
        mem.close()


def test_short_tags_still_append_once(tmp_path):
    mem = ConversationMemory(tmp_path / "memory.db")
    try:
        record_id = mem.add_record("s", "fact", "k", "v")
        mem.add_tag(record_id, "work")
        mem.add_tag(record_id, "work")
        mem.add_tag(record_id, "home")
        row = mem.db.execute(
            "SELECT tags FROM records WHERE id=?", (record_id,)).fetchone()
        assert json.loads(row["tags"]) == ["work", "home"]
    finally:
        mem.close()
