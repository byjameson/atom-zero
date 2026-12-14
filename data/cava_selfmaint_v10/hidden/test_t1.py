import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.conversation_memory import ConversationMemory


def _seed(memory):
    for rid, value in [("m_1", "first"), ("m_2", "second")]:
        memory.db.execute(
            "INSERT INTO records(id, session_id, type, key, value, state,"
            " confidence, valid_from, evidence, tags)"
            " VALUES (?,?,?,?,?,?,?,?,?,?)",
            (rid, "s", "fact", "dup", value, "active", 0.5,
             "2026-01-01T00:00:00", "[]", "[]"))
    memory.db.commit()


def test_active_by_key_picks_newest_same_second():
    memory = ConversationMemory(":memory:")
    try:
        _seed(memory)
        assert memory._active_by_key("s", "fact", "dup")["value"] == "second"
    finally:
        memory.close()


def test_add_record_updates_newest_duplicate():
    memory = ConversationMemory(":memory:")
    try:
        _seed(memory)
        assert memory.add_record("s", "fact", "dup", "third") == "m_2"
    finally:
        memory.close()
