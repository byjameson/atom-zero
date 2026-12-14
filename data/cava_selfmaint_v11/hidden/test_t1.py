import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.conversation_memory import ConversationMemory

LONG = ("bu cok uzun bir gorev metni ki baglam sinirini asmali "
        "ve kesilmesi gerekmeli")


def test_context_respects_limit():
    memory = ConversationMemory(":memory:")
    try:
        memory.add_record("s", "task", "t", LONG, state="open")
        out = memory.context("s", max_chars=10)
        assert len(out) <= 10
        assert out
    finally:
        memory.close()


def test_context_respects_tiny_limit():
    memory = ConversationMemory(":memory:")
    try:
        memory.add_record("s", "task", "t", LONG, state="open")
        out = memory.context("s", max_chars=5)
        assert len(out) <= 5
        assert out
    finally:
        memory.close()


def test_context_short_unchanged():
    memory = ConversationMemory(":memory:")
    try:
        memory.add_record("s", "task", "t", "kisa", state="open")
        out = memory.context("s", max_chars=4000)
        assert "kisa" in out
        assert "[truncated]" not in out
    finally:
        memory.close()


def test_context_empty():
    memory = ConversationMemory(":memory:")
    try:
        assert memory.context("nobody") == ""
    finally:
        memory.close()
