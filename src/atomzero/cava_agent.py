"""Cava Agent: the named Atom Zero agent facade.

This is the product-level entry point that combines:

- the typed conversation memory (``ConversationMemory``) and its context
  compiler;
- an optional ``AgentSession`` for model/tool execution.

It deliberately does not replace ``AgentSession`` yet. The facade gives the
agent a stable name and a memory-backed context API while the flat-transcript
vs typed-memory evaluation is still running.
"""
from __future__ import annotations

from atomzero.conversation_memory import ConversationMemory

AGENT_NAME = "Cava Agent"


class CavaAgent:
    name = AGENT_NAME

    def __init__(self, memory: ConversationMemory | None = None,
                 session=None):
        self.memory = memory or ConversationMemory(":memory:")
        self.session = session

    def observe(self, role: str, text: str, *,
                session_id: str = "default", source: str | None = None) -> dict:
        """Record a user/agent/tool turn and apply state transitions."""
        source = source or ("user" if role == "user" else "agent")
        return self.memory.add_turn(session_id, role, text, source=source)

    def context(self, query: str = "", *,
                session_id: str = "default", max_chars: int = 4000) -> str:
        """Compile the small working set for the next model call."""
        return self.memory.context(
            session_id, query=query, max_chars=max_chars)

    def records(self, session_id: str = "default", type: str | None = None,
                state: str | None = None) -> list[dict]:
        return self.memory.records(session_id, type=type, state=state)

    def search(self, query: str, *, session_id: str = "default",
               limit: int = 10) -> list[dict]:
        return self.memory.search(session_id, query, limit=limit)

    def close(self) -> None:
        self.memory.close()
