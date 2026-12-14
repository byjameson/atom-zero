import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.conversation_memory import ConversationMemory


def test_superseded_sorted():
    memory = ConversationMemory(":memory:")
    try:
        memory.add_record("s", "fact", "active", "active value")
        old1 = memory.add_record("s", "fact", "old1", "old one")
        old2 = memory.add_record("s", "fact", "old2", "old two")
        memory.transition(old1, "superseded")
        memory.transition(old2, "superseded")
        memory.add_record("other", "fact", "x", "other old")
        expected = [row["value"] for row in sorted(
            memory.records("s", state="superseded"),
            key=lambda row: row["id"])]
        assert memory.superseded_values("s") == expected
        assert set(expected) == {"old one", "old two"}
        assert memory.superseded_values("nobody") == []
    finally:
        memory.close()


def test_empty_session():
    memory = ConversationMemory(":memory:")
    try:
        assert memory.superseded_values("nobody") == []
    finally:
        memory.close()
