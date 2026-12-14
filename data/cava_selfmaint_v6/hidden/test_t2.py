import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.conversation_memory import ConversationMemory


def test_all_tags_unique_sorted():
    memory = ConversationMemory(":memory:")
    try:
        memory.add_record("s", "fact", "a", "va", tags=["alpha", "beta"])
        memory.add_record("s", "fact", "b", "vb", tags=["beta", "gamma"])
        memory.add_record("other", "fact", "c", "vc", tags=["zeta"])
        assert memory.all_tags("s") == ["alpha", "beta", "gamma"]
        assert memory.all_tags("nobody") == []
    finally:
        memory.close()


def test_empty_records():
    memory = ConversationMemory(":memory:")
    try:
        assert memory.all_tags("s") == []
    finally:
        memory.close()
