"""Hidden tests for tool_planner.execute_plan task_complete preflight."""
from __future__ import annotations

from atomzero.tool_planner import execute_plan


class _V226Human:
    def __init__(self, tasks=None, next_task=1):
        self.data = {"tasks": list(tasks or []), "next_task": next_task}

    def add_task(self, text):
        tid = int(self.data.get("next_task", 1))
        self.data["next_task"] = tid + 1
        self.data["tasks"].append(
            {"id": tid, "text": text, "status": "open"})
        return tid

    def complete_task(self, tid):
        for task in self.data["tasks"]:
            if int(task["id"]) == int(tid):
                task["status"] = "done"
                return True
        return False


class _V226Session:
    def __init__(self, tasks=None, next_task=1):
        self.human = _V226Human(tasks, next_task)
        self.docs = None
        self.safety = None


def test_add_then_missing_complete_leaves_no_task():
    session = _V226Session()
    result = execute_plan(session, [
        {"tool": "task_add", "args": {"text": "buy milk"}},
        {"tool": "task_complete", "args": {"id": 99}},
    ], confirm=True)
    assert result["status"] == "error"
    assert result["results"] == []
    assert session.human.data["tasks"] == []


def test_two_adds_then_missing_complete_leaves_no_tasks():
    session = _V226Session()
    result = execute_plan(session, [
        {"tool": "task_add", "args": {"text": "a"}},
        {"tool": "task_add", "args": {"text": "b"}},
        {"tool": "task_complete", "args": {"id": 99}},
    ], confirm=True)
    assert result["status"] == "error"
    assert result["results"] == []
    assert session.human.data["tasks"] == []


def test_existing_tasks_are_preserved_when_plan_is_rejected():
    existing = [{"id": 1, "text": "old", "status": "open"}]
    session = _V226Session(tasks=existing, next_task=2)
    result = execute_plan(session, [
        {"tool": "task_add", "args": {"text": "new"}},
        {"tool": "task_complete", "args": {"id": 99}},
    ], confirm=True)
    assert result["status"] == "error"
    assert result["results"] == []
    assert session.human.data["tasks"] == existing


def test_control_add_then_valid_complete_in_same_plan_still_works():
    session = _V226Session()
    result = execute_plan(session, [
        {"tool": "task_add", "args": {"text": "buy milk"}},
        {"tool": "task_complete", "args": {"id": 1}},
    ], confirm=True)
    assert result["status"] == "ok"
    assert session.human.data["tasks"] == [
        {"id": 1, "text": "buy milk", "status": "done"}]


def test_control_completing_existing_task_still_works():
    existing = [{"id": 3, "text": "old", "status": "open"}]
    session = _V226Session(tasks=existing, next_task=4)
    result = execute_plan(session, [
        {"tool": "task_complete", "args": {"id": 3}},
    ], confirm=True)
    assert result["status"] == "ok"
    assert session.human.data["tasks"][0]["status"] == "done"


def test_control_missing_complete_alone_is_error_without_mutation():
    session = _V226Session()
    result = execute_plan(session, [
        {"tool": "task_complete", "args": {"id": 7}},
    ], confirm=True)
    assert result["status"] == "error"
    assert session.human.data["tasks"] == []


def test_control_evidence_preflight_and_confirmation_unchanged():
    session = _V226Session()
    evidence = execute_plan(session, [
        {"tool": "task_add", "args": {"text": "buy milk"}},
        {"tool": "evidence", "args": {"source": "a.pdf"}},
    ], confirm=True)
    assert evidence["status"] == "error"
    assert session.human.data["tasks"] == []
    confirm = execute_plan(session, [
        {"tool": "task_add", "args": {"text": "buy milk"}},
    ])
    assert confirm["status"] == "confirmation_required"
    assert session.human.data["tasks"] == []
