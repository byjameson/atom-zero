"""Self-contained hidden tests for AgentSession._preview_delete_task."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from atomzero.agent_runtime import AgentSession


def _agent(tasks):
    agent = AgentSession.__new__(AgentSession)
    agent.pending_task_action = None
    agent.human = SimpleNamespace(data={"tasks": tasks})
    return agent


def test_preview_delete_task_skips_non_numeric_task_ids():
    agent = _agent([
        {"id": "oops", "text": "malformed"},
        {"id": 1, "text": "good task"},
    ])
    result = agent._preview_delete_task(1)
    assert result["reply"].startswith("Delete task 1: good task?")
    assert result["task"] == {"id": 1, "text": "good task"}
    assert agent.pending_task_action == {"action": "delete", "id": 1}


def test_preview_delete_task_skips_non_mapping_entries():
    agent = _agent([None, "junk", {"id": 1, "text": "good task"}])
    result = agent._preview_delete_task(1)
    assert result["reply"].startswith("Delete task 1: good task?")
    assert agent.pending_task_action == {"action": "delete", "id": 1}


def test_preview_delete_task_skips_nonfinite_task_ids():
    agent = _agent([
        {"id": float("inf"), "text": "bad"},
        {"id": float("nan"), "text": "bad too"},
        {"id": 1, "text": "good task"},
    ])
    result = agent._preview_delete_task(1)
    assert result["reply"].startswith("Delete task 1: good task?")
    assert agent.pending_task_action == {"action": "delete", "id": 1}


@pytest.mark.parametrize("tid", ["oops", None, [1]])
def test_preview_delete_task_invalid_tid_returns_not_found(tid):
    agent = _agent([{"id": 1, "text": "good task"}])
    result = agent._preview_delete_task(tid)
    assert result["reply"] == "I could not find that task."
    assert result["tool_calls"] == []
    assert agent.pending_task_action is None


@pytest.mark.parametrize("tid", [float("inf"), float("-inf")])
def test_preview_delete_task_nonfinite_tid_returns_not_found(tid):
    agent = _agent([{"id": 1, "text": "good task"}])
    result = agent._preview_delete_task(tid)
    assert result["reply"] == "I could not find that task."
    assert agent.pending_task_action is None


def test_preview_delete_task_non_list_tasks_returns_not_found():
    agent = _agent(None)
    result = agent._preview_delete_task(1)
    assert result["reply"] == "I could not find that task."
    assert agent.pending_task_action is None


def test_control_valid_task_preview():
    agent = _agent([{"id": 1, "text": "good task"}])
    result = agent._preview_delete_task(1)
    assert result["reply"] == (
        'Delete task 1: good task? Reply "confirm task delete" to remove it, '
        'or "cancel task delete".')
    assert result["tool_calls"] == [{"name": "preview_task_delete", "id": 1}]
    assert result["task"] == {"id": 1, "text": "good task"}
    assert agent.pending_task_action == {"action": "delete", "id": 1}


def test_control_missing_task_preview():
    agent = _agent([{"id": 2, "text": "other"}])
    result = agent._preview_delete_task(7)
    assert result["reply"] == "I could not find that task."
    assert result["tool_calls"] == []
    assert agent.pending_task_action is None


def test_control_malformed_entry_after_target_is_not_scanned():
    agent = _agent([
        {"id": 2, "text": "target"},
        {"id": "oops", "text": "later malformed"},
    ])
    result = agent._preview_delete_task(2)
    assert result["reply"].startswith("Delete task 2: target?")
    assert agent.pending_task_action == {"action": "delete", "id": 2}


def test_control_numeric_string_id_still_matches():
    agent = _agent([{"id": "2", "text": "string id"}])
    result = agent._preview_delete_task(2)
    assert result["reply"].startswith("Delete task 2: string id?")
    assert agent.pending_task_action == {"action": "delete", "id": 2}


def test_control_existing_pending_action_is_cleared_on_miss():
    agent = _agent([{"id": 2, "text": "other"}])
    agent.pending_task_action = {"action": "delete", "id": 2}
    result = agent._preview_delete_task(7)
    assert result["reply"] == "I could not find that task."
    assert agent.pending_task_action is None
