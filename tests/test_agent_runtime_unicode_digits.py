"""Hidden tests for AgentSession._chat tag-audit Unicode digit parsing."""
from __future__ import annotations

from atomzero.agent_runtime import AgentSession


def _agent(tmp_path):
    return AgentSession("s1", tmp_path / "memory.json")


def test_tag_audit_limit_superscript_digit_returns_error_reply(tmp_path):
    agent = _agent(tmp_path)
    result = agent.chat("tag audit limit \u00b2")
    assert result["reply"] == "Limit filter needs a number."
    assert result["tool_calls"] == []


def test_tag_audit_bare_superscript_digit_returns_error_reply(tmp_path):
    agent = _agent(tmp_path)
    result = agent.chat("tag audit \u00b2")
    assert result["tool_calls"] == []
    assert "tags must use" in result["reply"]


def test_tag_audit_limit_superscript3_returns_error_reply(tmp_path):
    agent = _agent(tmp_path)
    result = agent.chat("tag audit limit \u00b3")
    assert result["reply"] == "Limit filter needs a number."
    assert result["tool_calls"] == []


def test_tag_audit_limit_circled_one_returns_error_reply(tmp_path):
    agent = _agent(tmp_path)
    result = agent.chat("tag audit limit \u2460")
    assert result["reply"] == "Limit filter needs a number."
    assert result["tool_calls"] == []


def test_tag_audit_bare_circled_digit_returns_error_reply(tmp_path):
    agent = _agent(tmp_path)
    result = agent.chat("tag audit \u2460")
    assert result["tool_calls"] == []
    assert "tags must use" in result["reply"]


def test_control_valid_numeric_limit_and_keyword_limit(tmp_path):
    agent = _agent(tmp_path)
    agent.human.data["tag_audit"] = [
        {"action": "delete_tag", "tag": "work", "ts": "t", "updated": 1,
         "open": 1, "done": 0, "task_ids": [1]}]
    bare = agent.chat("tag audit 1")
    assert bare["tool_calls"][0]["name"] == "tag_audit"
    assert bare["tool_calls"][0]["limit"] == 1
    assert bare["tag_audit"]["count"] == 1
    keyword = agent.chat("tag audit limit 2")
    assert keyword["tool_calls"][0]["limit"] == 2
    assert keyword["tool_calls"][0]["count"] == 1


def test_control_valid_action_filter_still_works(tmp_path):
    agent = _agent(tmp_path)
    agent.human.data["tag_audit"] = [
        {"action": "delete_tag", "tag": "work", "ts": "t", "updated": 1,
         "open": 1, "done": 0, "task_ids": [1]}]
    result = agent.chat("tag audit action delete")
    assert result["tag_audit"]["count"] == 1
    assert result["tag_audit"]["action"] == "delete_tag"


def test_control_trailing_word_rejected_unchanged(tmp_path):
    agent = _agent(tmp_path)
    result = agent.chat("tag audit work nonsense")
    assert result["reply"] == "Unexpected word: nonsense"
    assert result["tool_calls"] == []


def test_control_help_and_time_commands_unaffected(tmp_path):
    agent = _agent(tmp_path)
    help_result = agent.chat("help")
    assert "tasks" in help_result["reply"]
    time_result = agent.chat("time")
    assert time_result["reply"].startswith("It is ")


def test_control_plain_text_with_superscript_is_not_tag_audit(tmp_path):
    agent = _agent(tmp_path)
    agent.human.respond = lambda text: "ok"
    result = agent.chat("hello \u00b2")
    assert result["reply"] == "ok"
