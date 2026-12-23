"""Hidden tests for briefing.sort_tasks non-finite task ID handling.

Defect: sort_tasks converts task["id"] with int(...) inside try/except
(TypeError, ValueError). Non-finite floats such as float("inf") and
float("-inf") raise OverflowError from int(), which escapes priority sorting
instead of falling back to the same default id (0) used for other malformed
IDs.
"""
from __future__ import annotations

import pytest

from atomzero.briefing import sort_tasks


def test_priority_sort_handles_positive_inf_task_id():
    tasks = [
        {"id": float("inf"), "text": "high", "priority": "high",
         "due": "2026-01-01"},
        {"id": 2, "text": "normal", "priority": "normal",
         "due": "2026-01-02"},
    ]
    result = sort_tasks(tasks, sort="priority")
    assert [task["text"] for task in result] == ["high", "normal"]
    assert result[0]["id"] == float("inf")


def test_priority_sort_handles_negative_inf_task_id():
    tasks = [
        {"id": 5, "text": "normal", "priority": "normal",
         "due": "2026-01-01"},
        {"id": float("-inf"), "text": "low", "priority": "low",
         "due": "2026-01-01"},
    ]
    result = sort_tasks(tasks, sort="priority")
    assert [task["text"] for task in result] == ["normal", "low"]


def test_inf_id_falls_back_to_zero_for_tie_breaking():
    tasks = [
        {"id": 3, "text": "three", "priority": "normal",
         "due": "2026-01-01"},
        {"id": float("inf"), "text": "inf", "priority": "normal",
         "due": "2026-01-01"},
    ]
    result = sort_tasks(tasks, sort="priority")
    assert [task["text"] for task in result] == ["inf", "three"]


def test_inf_id_does_not_mutate_task_records():
    tasks = [
        {"id": float("inf"), "text": "inf", "priority": "high",
         "due": "2026-01-01"},
        {"id": 1, "text": "one", "priority": "low",
         "due": "2026-01-02"},
    ]
    original = [dict(task) for task in tasks]
    result = sort_tasks(tasks, sort="priority")
    assert len(result) == 2
    assert tasks == original


def test_control_default_sort_returns_tasks_unchanged_with_inf_id():
    tasks = [
        {"id": 2, "text": "two", "priority": "low"},
        {"id": float("inf"), "text": "inf", "priority": "high"},
    ]
    assert sort_tasks(tasks) == tasks
    assert sort_tasks(tasks, sort="default") == tasks


def test_control_nan_and_malformed_ids_still_fall_back():
    tasks = [
        {"id": "not-a-number", "text": "string", "priority": "normal",
         "due": "2026-01-01"},
        {"id": None, "text": "none", "priority": "normal",
         "due": "2026-01-01"},
        {"id": float("nan"), "text": "nan", "priority": "normal",
         "due": "2026-01-01"},
        {"id": 4, "text": "four", "priority": "normal",
         "due": "2026-01-01"},
    ]
    result = sort_tasks(tasks, sort="priority")
    assert [task["text"] for task in result] == [
        "string", "none", "nan", "four"]


def test_control_valid_priority_order_unchanged():
    tasks = [
        {"id": 2, "text": "normal", "priority": "normal",
         "due": "2026-01-03"},
        {"id": 1, "text": "low", "priority": "low",
         "due": "2026-01-01"},
        {"id": 3, "text": "high", "priority": "high",
         "due": "2026-01-05"},
    ]
    result = sort_tasks(tasks, sort="priority")
    assert [task["text"] for task in result] == ["high", "normal", "low"]


def test_control_invalid_sort_rejected():
    with pytest.raises(ValueError, match="sort must be one of"):
        sort_tasks([], sort="bogus")
