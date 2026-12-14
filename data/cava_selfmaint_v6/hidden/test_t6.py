import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.conversation_memory import ConversationMemory


def test_last_event_text():
    memory = ConversationMemory(":memory:")
    try:
        assert memory.last_event_text("s") is None
        memory.add_event("s", "user", "user", "first")
        memory.add_event("s", "assistant", "agent", "second")
        memory.add_event("other", "user", "user", "other")
        assert memory.last_event_text("s") == "second"
        assert memory.last_event_text("other") == "other"
        assert memory.last_event_text("none") is None
    finally:
        memory.close()


def test_empty_session():
    memory = ConversationMemory(":memory:")
    try:
        assert memory.last_event_text("nobody") is None
    finally:
        memory.close()
