import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

import atomzero.conversation_memory as cm
from atomzero.conversation_memory import ConversationMemory


def test_clusters_same_second_newest_first(monkeypatch):
    monkeypatch.setattr(cm, "_now", lambda: "2026-01-01T00:00:00")
    memory = ConversationMemory(":memory:")
    try:
        first = memory.add_record("s", "fact", "a", "alpha")
        second = memory.add_record("s", "fact", "b", "beta")
        memory.propose_cluster("s", "one", [first], summary="s1")
        memory.propose_cluster("s", "two", [second], summary="s2")
        assert [row["name"] for row in memory.clusters("s")] == [
            "two", "one"]
    finally:
        memory.close()


def test_clusters_empty():
    memory = ConversationMemory(":memory:")
    try:
        assert memory.clusters("nobody") == []
    finally:
        memory.close()
