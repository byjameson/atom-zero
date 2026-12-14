import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.conversation_memory import ConversationMemory


def test_event_count_isolated():
    memory = ConversationMemory(":memory:")
    try:
        assert memory.event_count("s") == 0
        memory.add_turn("s", "user", "hello there")
        memory.add_turn("s", "assistant", "hi")
        memory.add_turn("other", "user", "hello")
        assert memory.event_count("s") == 2
        assert memory.event_count("other") == 1
    finally:
        memory.close()


def test_event_count_unknown():
    memory = ConversationMemory(":memory:")
    try:
        assert memory.event_count("nobody") == 0
    finally:
        memory.close()
