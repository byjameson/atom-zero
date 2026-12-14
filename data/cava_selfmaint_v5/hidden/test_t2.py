import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.cava_agent import CavaAgent
from atomzero.conversation_memory import ConversationMemory

NOW = datetime(2026, 2, 1, tzinfo=timezone.utc)


def test_agent_overdue_sorted():
    memory = ConversationMemory(":memory:")
    agent = CavaAgent(memory=memory)
    try:
        memory.add_record("default", "task", "late", "late task",
                          state="open", tags=["due:2026-01-20"])
        memory.add_record("default", "task", "early", "early task",
                          state="open", tags=["due:2026-01-05"])
        memory.add_record("default", "task", "today", "today task",
                          state="open", tags=["due:2026-02-01"])
        memory.add_record("default", "task", "future", "future task",
                          state="open", tags=["due:2026-04-01"])
        assert agent.overdue_tasks(now=NOW) == ["early task", "late task"]
    finally:
        memory.close()


def test_agent_invalid_and_empty():
    memory = ConversationMemory(":memory:")
    agent = CavaAgent(memory=memory)
    try:
        memory.add_record("default", "task", "bad", "bad task",
                          state="open", tags=["due:nope"])
        assert agent.overdue_tasks(now=NOW) == []
        assert agent.overdue_tasks(session_id="other", now=NOW) == []
    finally:
        memory.close()
