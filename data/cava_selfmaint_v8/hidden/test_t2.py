import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

import atomzero.conversation_memory as cm
from atomzero.conversation_memory import ConversationMemory


def test_same_second_newest_first(monkeypatch):
    monkeypatch.setattr(cm, "_now", lambda: "2026-01-01T00:00:00")
    memory = ConversationMemory(":memory:")
    try:
        memory.add_record("s", "fact", "a", "first")
        memory.add_record("s", "fact", "b", "second")
        assert [row["value"] for row in memory.records("s")] == [
            "second", "first"]
    finally:
        memory.close()


def test_timestamps_and_filters(monkeypatch):
    clock = {"now": "2026-01-01T00:00:00"}
    monkeypatch.setattr(cm, "_now", lambda: clock["now"])
    memory = ConversationMemory(":memory:")
    try:
        memory.add_record("s", "fact", "a", "first")
        clock["now"] = "2026-01-02T00:00:00"
        memory.add_record("s", "fact", "b", "second")
        old = memory.add_record("s", "fact", "c", "old")
        memory.transition(old, "superseded")
        assert [row["value"] for row in memory.records("s")] == [
            "old", "second", "first"]
        assert [row["value"]
                for row in memory.records("s", state="superseded")] == ["old"]
    finally:
        memory.close()
