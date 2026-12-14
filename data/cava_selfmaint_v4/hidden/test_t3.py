import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.cava_agent import CavaAgent
from atomzero.conversation_memory import ConversationMemory


def test_active_only_sorted_by_id():
    memory = ConversationMemory(":memory:")
    try:
        memory.add_record("s", "fact", "first fact", "alpha fact")
        memory.add_record("s", "fact", "second fact", "beta fact")
        old = memory.add_record("s", "fact", "old fact", "old fact")
        memory.transition(old, "superseded")
        expected = [row["value"] for row in
                    sorted(memory.records("s", "fact", "active"),
                           key=lambda row: row["id"])]
        assert memory.active_facts("s") == expected
        assert set(expected) == {"alpha fact", "beta fact"}
        assert "old fact" not in memory.active_facts("s")
    finally:
        memory.close()


def test_empty_session():
    memory = ConversationMemory(":memory:")
    try:
        assert memory.active_facts("nobody") == []
    finally:
        memory.close()


def test_facade_default_session():
    memory = ConversationMemory(":memory:")
    agent = CavaAgent(memory=memory)
    try:
        memory.add_record("default", "fact", "only", "remembered value")
        assert agent.active_facts() == ["remembered value"]
    finally:
        memory.close()
