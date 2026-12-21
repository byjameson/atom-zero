"""Hidden tests for CavaAgent.respond cancel/permit precedence over memory queries."""
from __future__ import annotations

import pytest

from atomzero.cava_agent import CavaAgent


class _Session:
    def __init__(self, reply: str = "session reply") -> None:
        self.reply = reply
        self.seen: list[str] = []

    def chat(self, text: str) -> dict:
        self.seen.append(text)
        return {"reply": self.reply, "tool_calls": [], "sources": []}


def _agent() -> tuple[CavaAgent, _Session]:
    session = _Session()
    return CavaAgent(session=session), session


def test_cancel_rule_without_active_target_delegates_to_session():
    agent, session = _agent()
    try:
        result = agent.respond("cancel that rule")
        assert session.seen == ["cancel that rule"]
        assert result["reply"] == "session reply"
    finally:
        agent.close()


def test_cancel_rule_question_delegates_to_session():
    agent, session = _agent()
    try:
        result = agent.respond("cancel what rule?")
        assert session.seen == ["cancel what rule?"]
        assert result["reply"] == "session reply"
    finally:
        agent.close()


def test_stop_decision_without_target_delegates_to_session():
    agent, session = _agent()
    try:
        result = agent.respond("stop that decision")
        assert session.seen == ["stop that decision"]
        assert result["reply"] == "session reply"
    finally:
        agent.close()


def test_cancel_decision_question_delegates_to_session():
    agent, session = _agent()
    try:
        result = agent.respond("cancel that decision?")
        assert session.seen == ["cancel that decision?"]
        assert result["reply"] == "session reply"
    finally:
        agent.close()


def test_permit_turn_with_summary_word_delegates_to_session():
    agent, session = _agent()
    try:
        result = agent.respond("go ahead summary")
        assert session.seen == ["go ahead summary"]
        assert result["reply"] == "session reply"
    finally:
        agent.close()


def test_control_cancel_active_rule_still_short_circuits():
    agent, session = _agent()
    try:
        agent.observe("user", "Always run the tests before publishing.")
        result = agent.respond("Cancel that rule.")
        assert "state transition" in result["reply"]
        assert session.seen == []
        assert agent.records(type="constraint", state="active") == []
        revoked = agent.records(type="constraint", state="revoked")
        assert len(revoked) == 1
    finally:
        agent.close()


def test_control_memory_constraint_query_still_answers_without_session():
    agent, session = _agent()
    try:
        agent.observe("user", "Always run the tests before publishing.")
        result = agent.respond("what are my constraints?")
        assert "Active constraints" in result["reply"]
        assert "Always run the tests" in result["reply"]
        assert session.seen == []
    finally:
        agent.close()


def test_control_cancel_without_memory_keyword_still_delegates():
    agent, session = _agent()
    try:
        result = agent.respond("cancel the task")
        assert session.seen == ["cancel the task"]
        assert result["reply"] == "session reply"
    finally:
        agent.close()


def test_control_permit_phrase_without_answer_trigger_delegates():
    agent, session = _agent()
    try:
        result = agent.respond("go ahead")
        assert session.seen == ["go ahead"]
        assert result["reply"] == "session reply"
    finally:
        agent.close()


def test_control_plain_turn_delegates_to_session():
    agent, session = _agent()
    try:
        result = agent.respond("hello there")
        assert session.seen == ["hello there"]
        assert result["reply"] == "session reply"
        events = agent.memory.export("default")["events"]
        assert [event["role"] for event in events] == ["user", "assistant"]
    finally:
        agent.close()


def test_control_memory_summary_query_after_observation():
    agent, session = _agent()
    try:
        agent.observe("user", "Always run the tests before publishing.")
        result = agent.respond("what is my summary?")
        assert "Open tasks:" in result["reply"]
        assert "constraints: 1" in result["reply"]
        assert session.seen == []
    finally:
        agent.close()
