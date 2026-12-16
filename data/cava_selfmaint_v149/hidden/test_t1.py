import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.conversation_memory import ConversationMemory


def test_generator_tags_reach_the_fts_index(tmp_path):
    mem = ConversationMemory(tmp_path / "memory.db")
    try:
        record_id = mem.add_record(
            "s", "fact", "target", "v", tags=(t for t in ["alpha", "zeta"]))
        for i in range(10):
            mem.add_record("s", "fact", f"k{i}", f"other {i}")
        row = mem.db.execute(
            "SELECT tags FROM records_fts WHERE record_id=?",
            (record_id,)).fetchone()
        assert row["tags"] == "alpha zeta"
        assert any(h["id"] == record_id for h in mem.search("s", "zeta"))
    finally:
        mem.close()


def test_list_tags_still_work(tmp_path):
    mem = ConversationMemory(tmp_path / "memory.db")
    try:
        record_id = mem.add_record("s", "fact", "k", "v", tags=["a", "b"])
        row = mem.db.execute(
            "SELECT tags FROM records WHERE id=?", (record_id,)).fetchone()
        assert row["tags"] == '["a", "b"]'
    finally:
        mem.close()
