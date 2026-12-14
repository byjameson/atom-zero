import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

import atomzero.conversation_memory as cm
from atomzero.conversation_memory import ConversationMemory


def test_search_fallback_same_second(monkeypatch):
    monkeypatch.setattr(cm, "_now", lambda: "2026-01-01T00:00:00")
    memory = ConversationMemory(":memory:")
    try:
        memory.add_record("s", "fact", "a", "alpha")
        memory.add_record("s", "fact", "b", "beta")
        assert [row["value"] for row in memory.search("s", "zzz")] == [
            "beta", "alpha"]
    finally:
        memory.close()


def test_search_normal_still_works():
    memory = ConversationMemory(":memory:")
    try:
        memory.add_record("s", "fact", "a", "alpha gamma")
        assert [row["value"] for row in memory.search("s", "alpha")] == [
            "alpha gamma"]
    finally:
        memory.close()
