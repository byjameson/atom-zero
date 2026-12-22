"""Hidden tests for briefing.set_task_priority task ID overflow handling.

Defect: set_task_priority does tid = int(tid) inside try/except
(TypeError, ValueError). Non-finite floats such as float("inf") and
float("-inf") raise OverflowError from int(), which escapes instead of the
documented ValueError("task ID must be an integer").
"""
from __future__ import annotations

import pytest

from atomzero.briefing import set_task_priority


def _data():
    return {
        "tasks": [
            {"id": 1, "text": "first", "status": "open", "priority": "low"},
            {"id": 2, "text": "second", "status": "open",
             "priority": "normal"},
        ]
    }


def test_inf_task_id_raises_value_error():
    with pytest.raises(ValueError, match="task ID must be an integer"):
        set_task_priority(_data(), float("inf"), "high")


def test_negative_inf_task_id_raises_value_error():
    with pytest.raises(ValueError, match="task ID must be an integer"):
        set_task_priority(_data(), float("-inf"), "high")


def test_inf_task_id_leaves_tasks_unchanged():
    data = _data()
    with pytest.raises(ValueError, match="task ID must be an integer"):
        set_task_priority(data, float("inf"), "high")
    assert [task["priority"] for task in data["tasks"]] == ["low", "normal"]
    assert all("prioritized" not in task for task in data["tasks"])


def test_inf_task_id_checked_before_priority():
    with pytest.raises(ValueError, match="task ID must be an integer"):
        set_task_priority(_data(), float("-inf"), "urgent")


def test_control_valid_int_task_id_updates_priority():
    data = _data()
    task = set_task_priority(data, 2, "high")
    assert task["id"] == 2
    assert task["priority"] == "high"
    assert task["prioritized"]
    assert data["tasks"][1]["priority"] == "high"


def test_control_valid_string_task_id_updates_priority():
    data = _data()
    task = set_task_priority(data, "1", "normal")
    assert task["id"] == 1
    assert task["priority"] == "normal"


def test_control_all_valid_priorities_accepted():
    for priority in ("low", "normal", "high"):
        data = _data()
        task = set_task_priority(data, 1, priority)
        assert task["priority"] == priority


def test_control_invalid_priority_rejected():
    data = _data()
    with pytest.raises(ValueError, match="priority must be one of"):
        set_task_priority(data, 1, "urgent")
    assert data["tasks"][0]["priority"] == "low"


def test_control_missing_task_id_raises_not_found():
    with pytest.raises(ValueError, match="task 99 not found"):
        set_task_priority(_data(), 99, "high")


def test_control_non_numeric_task_id_raises_value_error():
    with pytest.raises(ValueError, match="task ID must be an integer"):
        set_task_priority(_data(), "abc", "high")


def test_control_none_task_id_raises_value_error():
    with pytest.raises(ValueError, match="task ID must be an integer"):
        set_task_priority(_data(), None, "high")


def test_control_huge_int_task_id_raises_not_found():
    with pytest.raises(ValueError, match="not found"):
        set_task_priority(_data(), 10 ** 400, "high")


def test_control_string_task_ids_match():
    data = {"tasks": [{"id": "7", "text": "seven", "status": "open",
                       "priority": "low"}]}
    task = set_task_priority(data, 7, "high")
    assert task["id"] == "7"
    assert task["priority"] == "high"


def test_control_non_dict_tasks_skipped_and_none_session():
    data = {"tasks": ["bad", {"id": 3, "text": "three", "status": "open",
                              "priority": "low"}]}
    task = set_task_priority(data, 3, "high")
    assert task["priority"] == "high"
    with pytest.raises(ValueError, match="task 1 not found"):
        set_task_priority(None, 1, "high")
