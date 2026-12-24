"""Cava Agent: the named Atom Zero agent facade.

This is the product-level entry point that combines:

- the typed conversation memory (``ConversationMemory``) and its context
  compiler;
- an optional ``AgentSession`` for model/tool execution.

It deliberately does not replace ``AgentSession`` yet. The facade gives the
agent a stable name and a memory-backed context API; the flat-transcript vs
typed-memory evaluation is complete, and memory search now offers lexical,
deterministic hybrid and optional local neural modes.
"""
from __future__ import annotations

import re

from atomzero.conversation_memory import (
    CANCEL_RE,
    PERMIT_RE,
    ConversationMemory,
)
from atomzero.priority import rank_tasks

AGENT_NAME = "Cava Agent"

_OPEN_TASK_STATES = frozenset({"open", "in_progress", "blocked"})

_QUERY_LEAD = re.compile(
    r"(?i)^\s*(what|which|who|where|when|why|how|show|list|tell|display|"
    r"print|give|neler|nedir|hangi|göster|listele|var mı)\b")
_IMPERATIVE_LEAD = re.compile(
    r"(?i)^\s*(send|run|fix|make|create|add|upload|check|delete|remove|"
    r"update|write|start|open|close|build|schedule|plan|remember|note|"
    r"gönder|yap|ekle|sil|güncelle|aç|kapat|başlat|durdur|kontrol)\b")


def _looks_like_memory_query(text: str) -> bool:
    """State questions are intercepted; imperative turns still get recorded."""
    stripped = str(text or "").strip()
    if not stripped:
        return False
    if _IMPERATIVE_LEAD.match(stripped):
        return False
    if stripped.endswith("?"):
        return True
    if len(stripped.split()) <= 3:
        return True
    return bool(_QUERY_LEAD.match(stripped))

_MEMORY_QUERIES = (
    ("blocked", re.compile(r"(?i)\b(blok\w*|blocked|takıl\w*|bekliyor)\b")),
    ("done", re.compile(r"(?i)\b(yapılan\w*|tamamlan\w*|biten\w*|done|completed)\b")),
    ("decisions", re.compile(r"(?i)\b(karar\w*|decision\w*|decided)\b")),
    ("constraints", re.compile(r"(?i)\b(kısıt\w*|constraint\w*|yasak\w*|yapılmayacak\w*|rule\w*)\b")),
    ("todo", re.compile(r"(?i)\b(yapılacak\w*|açık görev\w*|todo\w*|open task\w*|next)\b")),
    ("priority", re.compile(r"(?i)\b(öncelik\w*|priority|importance|important)\b")),
    ("summary", re.compile(r"(?i)\b(özet\w*|summary|durum\w*|status)\b")),
)


class CavaAgent:
    name = AGENT_NAME

    def __init__(self, memory: ConversationMemory | None = None,
                 session=None, classifier=None, extractor=None):
        self.memory = memory or ConversationMemory(":memory:")
        self._owns_memory = memory is None
        if classifier is not None:
            self.memory.set_classifier(classifier)
        self.session = session
        self.extractor = extractor

    def observe(self, role: str, text: str, *,
                session_id: str = "default", source: str | None = None,
                label: str = "") -> dict:
        """Record a user/agent/tool turn and apply state transitions."""
        source = source or (
            "user" if role == "user" else "tool" if role == "tool"
            else "agent")
        if label:
            return self.memory.add_turn(
                session_id, role, text, source=source, label=label)
        return self.memory.add_turn(session_id, role, text, source=source)

    def respond(self, text: str, *, session_id: str = "default") -> dict:
        """Record the turn, apply state transitions, then call the session.

        Deterministic transitions (cancel/revoke/permit) short-circuit the
        model: the state change is reported without asking a small model to
        regenerate it. Normal turns are delegated to ``AgentSession.chat``.
        """
        result = None
        if CANCEL_RE.search(text) or PERMIT_RE.search(text):
            # A cancel/permit turn is a state transition, not a query; run
            # it before memory_answer can intercept a word like "rule".
            result = self.observe("user", text, session_id=session_id)
            if result["transitions"]:
                count = len(result["transitions"])
                return {
                    "reply": f"Memory updated ({count} state transition).",
                    "tool_calls": [], "sources": [],
                    "memory": result,
                }
        memory_reply = (
            None if result is not None
            else self.memory_answer(text, session_id=session_id))
        if memory_reply is not None:
            if result is None:
                # Keep the transcript without letting the question create
                # typed records (a query is not a task or a decision).
                self.memory.add_event(session_id, "user", "user", text)
            return memory_reply
        if result is None:
            result = self.observe("user", text, session_id=session_id)
            if result["transitions"]:
                count = len(result["transitions"])
                return {
                    "reply": f"Memory updated ({count} state transition).",
                    "tool_calls": [], "sources": [],
                    "memory": result,
                }
        if self.session is None:
            return {
                "reply": self.context(text, session_id=session_id),
                "tool_calls": [], "sources": [],
                "memory": result,
            }
        answer = self.session.chat(text)
        raw_reply = answer.get("reply")
        reply_text = "" if raw_reply is None else str(raw_reply)
        answer["reply"] = reply_text
        if reply_text:
            assistant_result = self.observe(
                "assistant", reply_text, session_id=session_id,
                source="agent")
            result = {
                **result,
                "records": result["records"] + assistant_result["records"],
                "transitions": (result["transitions"]
                                + assistant_result["transitions"]),
            }
        answer["memory"] = result
        return answer

    def context(self, query: str = "", *,
                session_id: str = "default", max_chars: int = 4000,
                search_mode: str = "lexical") -> str:
        """Compile the small working set for the next model call."""
        return self.memory.context(
            session_id, query=query, max_chars=max_chars, include_ids=False,
            search_mode=search_mode)

    def retrieve_archive(self, query: str, *,
                         session_id: str = "default",
                         max_chars: int = 600) -> str:
        """Deterministically retrieve a bounded archived excerpt."""
        return self.memory.retrieve_archive(
            query, session_id=session_id, max_chars=max_chars)

    def compact(self, session_id: str = "default", *,
                max_chars: int = 1200) -> dict:
        """Deterministically reconstruct bounded state + archive pointers."""
        return self.memory.compact(
            session_id, max_chars=max_chars)

    def wire_session_context(self, *, session_id: str = "default",
                             search_mode: str = "lexical"):
        """Opt in: make the attached AgentSession use typed memory context."""
        if self.session is None:
            raise ValueError("no agent session attached")
        self.session.context_provider = (
            lambda query: self.context(query, session_id=session_id,
                                       search_mode=search_mode))
        return self.session

    def propose_records(self, text: str) -> list[dict]:
        """Ask the optional extractor for proposals; never write them."""
        if self.extractor is None:
            return []
        return self.extractor.propose(text)

    def records(self, session_id: str = "default", type: str | None = None,
                state: str | None = None) -> list[dict]:
        return self.memory.records(session_id, type=type, state=state)

    def views(self, session_id: str = "default") -> dict[str, list[dict]]:
        """Explicit to-do / done / cancelled / not-to-do views."""
        return self.memory.views(session_id)

    def ranked_tasks(self, session_id: str = "default") -> list[dict]:
        """Open tasks ordered by deterministic importance, not model guess."""
        tasks = [
            task for task in self.records(session_id, "task")
            if task.get("state") in _OPEN_TASK_STATES
        ]
        return rank_tasks(tasks)

    def memory_answer(self, text: str, *,
                      session_id: str = "default") -> dict | None:
        """Answer a state question without calling the model."""
        if not isinstance(text, str) or not _looks_like_memory_query(text):
            return None
        kind = None
        for name, pattern in _MEMORY_QUERIES:
            if pattern.search(text):
                kind = name
                break
        if kind is None:
            return None
        views = self.views(session_id)
        if kind == "priority":
            ranked = self.ranked_tasks(session_id)
            if ranked:
                lines = [
                    f"- {row['value']} (score {row['score']}: "
                    f"{', '.join(row['reasons']) or 'default'})"
                    for row in ranked]
                reply = "Tasks by priority:\n" + "\n".join(lines)
            else:
                reply = "Tasks by priority: none."
            return {
                "reply": reply,
                "tool_calls": [{"name": "memory", "view": "priority"}],
                "sources": [], "memory": views,
            }
        if kind == "blocked":
            rows = [row for row in views["todo"] if row["state"] == "blocked"]
            title = "Blocked tasks"
        elif kind == "summary":
            rows = []
            title = "State summary"
        else:
            rows = views.get(kind, [])
            title = {
                "done": "Done tasks",
                "decisions": "Active decisions",
                "constraints": "Active constraints",
                "todo": "Open tasks",
            }[kind]
        if kind == "summary":
            reply = (
                f"Open tasks: {len(views['todo'])}; "
                f"constraints: {len(views['constraints'])}; "
                f"decisions: {len(views['decisions'])}; "
                f"done: {len(views['done'])}; "
                f"cancelled: {len(views['cancelled'])}; "
                f"clusters: {len(views.get('clusters', []))}.")
        elif rows:
            reply = title + ":\n" + "\n".join(
                f"- {row['value']}" for row in rows)
        else:
            reply = f"{title}: none."
        return {
            "reply": reply,
            "tool_calls": [{"name": "memory", "view": kind}],
            "sources": [],
            "memory": views,
        }

    def search(self, query: str, *, session_id: str = "default",
               limit: int = 10, mode: str = "lexical") -> list[dict]:
        """Search the typed memory; ``mode`` is lexical, hybrid or neural."""
        return self.memory.search(session_id, query, limit=limit, mode=mode)

    def add_tag(self, record_id: str, tag: str, *,
                confidence: float = 0.6, source: str = "user") -> dict:
        return self.memory.add_tag(
            record_id, tag, confidence=confidence, source=source)

    def propose_cluster(self, name: str, record_ids, *,
                        session_id: str = "default", summary: str = "",
                        confidence: float = 0.5,
                        source: str = "classifier") -> str:
        return self.memory.propose_cluster(
            session_id, name, record_ids, summary=summary,
            confidence=confidence, source=source)

    def consolidate(self, *, session_id: str = "default",
                    min_size: int = 3) -> list[str]:
        return self.memory.consolidate(session_id, min_size=min_size)

    def clusters(self, session_id: str = "default") -> list[dict]:
        return self.memory.clusters(session_id)

    def close(self) -> None:
        if self._owns_memory:
            self.memory.close()
