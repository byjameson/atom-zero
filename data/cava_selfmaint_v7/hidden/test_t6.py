import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.conversation_memory import ConversationMemory


def test_event_texts_order():
    memory = ConversationMemory(":memory:")
    try:
        assert memory.event_texts("s") == []
        memory.add_event("s", "user", "user", "first")
        memory.add_event("s", "assistant", "agent", "second")
        memory.add_event("other", "user", "user", "other")
        assert memory.event_texts("s") == ["first", "second"]
        assert memory.event_texts("other") == ["other"]
        assert memory.event_texts("none") == []
    finally:
        memory.close()


def test_empty_session():
    memory = ConversationMemory(":memory:")
    try:
        assert memory.event_texts("nobody") == []
    finally:
        memory.close()
