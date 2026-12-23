"""Hidden tests for tool_planner.execute_plan malformed persisted task values.

Defect: execute_plan preflights persisted tasks with int(task.get("id")) and
the next-task counter with int(human_data.get("next_task", 0)). Both except
clauses omit OverflowError, so infinite float values persisted in a human
memory file crash even read-only plans instead of being ignored like other
malformed IDs/counters.
"""
from __future__ import annotations

import copy

from atomzero.tool_planner import execute_plan


class _Human:
    def __init__(self, tasks=None, next_task=1):
        self.data = {
            "tasks": copy.deepcopy(list(tasks or [])),
            "next_task": next_task,
        }
        self.add_calls = []

    def add_task(self, text):
        self.add_calls.append(text)
        try:
            tid = int(self.data.get("next_task", 1))
        except (OverflowError, TypeError, ValueError):
            tid = 1
        self.data["tasks"].append(
            {"id": tid, "text": text, "status": "open"})
        self.data["next_task"] = tid + 1
        return tid

    def complete_task(self, tid):
        for task in self.data.get("tasks", []):
            try:
                matches = int(task.get("id")) == int(tid)
            except (OverflowError, TypeError, ValueError):
                matches = False
            if matches:
                task["status"] = "done"
                return True
        return False


class _Session:
    def __init__(self, tasks=None, next_task=1, human=True):
        self.human = _Human(tasks, next_task) if human else None
        self.docs = None
        self.safety = None
        self.plan_runs = []

    def record_plan_run(self, result):
        self.plan_runs.append(result)


def test_infinite_next_task_allows_readonly_plan():
    session = _Session(next_task=float("inf"))
    result = execute_plan(session, [{"tool": "time"}])
    assert result["status"] == "ok"
    assert result["results"][0]["tool"] == "time"


def test_negative_infinite_next_task_allows_readonly_plan():
    session = _Session(next_task=float("-inf"))
    result = execute_plan(session, [{"tool": "time"}])
    assert result["status"] == "ok"


def test_infinite_task_id_is_ignored_for_readonly_plan():
    session = _Session(tasks=[
        {"id": float("inf"), "text": "bad", "status": "open"},
    ], next_task=2)
    result = execute_plan(session, [{"tool": "time"}])
    assert result["status"] == "ok"


def test_negative_infinite_task_id_is_ignored_for_readonly_plan():
    session = _Session(tasks=[
        {"id": float("-inf"), "text": "bad", "status": "open"},
    ], next_task=2)
    result = execute_plan(session, [{"tool": "time"}])
    assert result["status"] == "ok"


def test_infinite_task_id_and_next_task_together_do_not_crash():
    session = _Session(tasks=[
        {"id": float("inf"), "text": "bad", "status": "open"},
    ], next_task=float("inf"))
    result = execute_plan(session, [{"tool": "time"}])
    assert result["status"] == "ok"


def test_infinite_next_task_still_completes_known_existing_task():
    session = _Session(tasks=[
        {"id": 2, "text": "old", "status": "open"},
    ], next_task=float("inf"))
    result = execute_plan(session, [
        {"tool": "task_complete", "args": {"id": 2}},
    ], confirm=True)
    assert result["status"] == "ok"
    assert session.human.data["tasks"][0]["status"] == "done"


def test_infinite_task_id_ignored_when_completing_valid_existing_task():
    session = _Session(tasks=[
        {"id": float("inf"), "text": "bad", "status": "open"},
        {"id": 2, "text": "old", "status": "open"},
    ], next_task=float("inf"))
    result = execute_plan(session, [
        {"tool": "task_complete", "args": {"id": 2}},
    ], confirm=True)
    assert result["status"] == "ok"
    assert session.human.data["tasks"][1]["status"] == "done"


def test_infinite_next_task_add_then_missing_complete_has_no_side_effect():
    session = _Session(next_task=float("inf"))
    result = execute_plan(session, [
        {"tool": "task_add", "args": {"text": "buy milk"}},
        {"tool": "task_complete", "args": {"id": 99}},
    ], confirm=True)
    assert result["status"] == "error"
    assert result["results"] == []
    assert session.human.data["tasks"] == []
    assert session.human.add_calls == []


def test_task_add_alone_with_infinite_next_task_reaches_human_handler():
    session = _Session(next_task=float("inf"))
    result = execute_plan(session, [
        {"tool": "task_add", "args": {"text": "buy milk"}},
    ], confirm=True)
    assert result["status"] == "ok"
    assert session.human.add_calls == ["buy milk"]
    assert result["results"][0]["result"]["id"] == 1


def test_control_other_malformed_next_task_values_already_tolerated():
    for next_task in (float("nan"), "bad", None):
        session = _Session(next_task=next_task)
        result = execute_plan(session, [{"tool": "time"}])
        assert result["status"] == "ok"


def test_control_non_infinite_malformed_task_ids_already_tolerated():
    session = _Session(tasks=[
        {"id": "bad", "text": "a"},
        {"id": None, "text": "b"},
        {"text": "c"},
        {"id": 3, "text": "old", "status": "open"},
    ], next_task=4)
    result = execute_plan(session, [
        {"tool": "task_complete", "args": {"id": 3}},
    ], confirm=True)
    assert result["status"] == "ok"
    assert session.human.data["tasks"][3]["status"] == "done"


def test_control_valid_next_task_add_and_complete_in_same_plan_works():
    session = _Session(next_task=1)
    result = execute_plan(session, [
        {"tool": "task_add", "args": {"text": "buy milk"}},
        {"tool": "task_complete", "args": {"id": 1}},
    ], confirm=True)
    assert result["status"] == "ok"
    assert session.human.data["tasks"] == [
        {"id": 1, "text": "buy milk", "status": "done"}]


def test_control_missing_human_readonly_plan_works():
    session = _Session(human=False)
    result = execute_plan(session, [{"tool": "time"}])
    assert result["status"] == "ok"


def test_control_confirmation_required_still_blocks_task_add():
    session = _Session(next_task=1)
    result = execute_plan(session, [
        {"tool": "task_add", "args": {"text": "buy milk"}},
    ])
    assert result["status"] == "confirmation_required"
    assert session.human.data["tasks"] == []
    assert session.human.add_calls == []
