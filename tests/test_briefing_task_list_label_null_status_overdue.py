"""Hidden tests for briefing._task_list_label null/empty status overdue.

Defect: _task_list_label() computes open status with
``task.get("status", "open") == "open"``. A task whose status key is present
but null or empty is treated as open everywhere else in briefing.py
(_open_tasks, _task_due_label, _task_overdue, task_list_view filters and
build_briefing all normalize with ``str(task.get("status", "open") or "open")``),
but the rendered task-list label omits ", overdue" for those tasks.
"""
from __future__ import annotations

from atomzero.briefing import _task_list_label, task_list_view


def _task(task_id=1, text="ship report", status="open",
          due="2026-01-01"):
    return {"id": task_id, "text": text, "status": status, "due": due}


def test_label_null_status_overdue_matches_open_label():
    expected = "1 ship report (due 2026-01-01, overdue)"
    assert _task_list_label(_task(status="open"), "2026-01-02") == expected
    assert _task_list_label(_task(status=None), "2026-01-02") == expected


def test_label_empty_status_is_overdue():
    assert _task_list_label(_task(status=""), "2026-01-02") == (
        "1 ship report (due 2026-01-01, overdue)")


def test_task_list_view_all_marks_null_status_overdue():
    view = task_list_view({"tasks": [_task(status=None)]},
                          status="all", now="2026-01-02")
    assert view["count"] == 1
    assert view["text"] == (
        "All tasks: 1 ship report (due 2026-01-01, overdue)")


def test_task_list_view_open_filter_marks_null_status_overdue():
    view = task_list_view({"tasks": [_task(status=None)]},
                          status="open", now="2026-01-02")
    assert view["count"] == 1
    assert view["text"] == (
        "Open tasks: 1 ship report (due 2026-01-01, overdue)")


def test_task_list_view_all_marks_empty_status_overdue():
    view = task_list_view({"tasks": [_task(status="")]},
                          status="all", now="2026-01-02")
    assert view["text"] == (
        "All tasks: 1 ship report (due 2026-01-01, overdue)")


def test_task_list_view_mixed_null_open_and_done_tasks():
    tasks = [
        _task(task_id=1, text="open report", status=None),
        _task(task_id=2, text="done report", status="done"),
    ]
    view = task_list_view({"tasks": tasks}, status="all", now="2026-01-02")
    assert "1 open report (due 2026-01-01, overdue)" in view["text"]
    assert "2 done report (due 2026-01-01)" in view["text"]
    assert "done report (due 2026-01-01, overdue)" not in view["text"]


def test_control_open_status_still_marks_overdue():
    view = task_list_view({"tasks": [_task(status="open")]},
                          status="all", now="2026-01-02")
    assert view["text"] == (
        "All tasks: 1 ship report (due 2026-01-01, overdue)")


def test_control_missing_status_still_defaults_to_open_overdue():
    task = {"id": 1, "text": "ship report", "due": "2026-01-01"}
    assert _task_list_label(task, "2026-01-02") == (
        "1 ship report (due 2026-01-01, overdue)")


def test_control_done_task_is_not_overdue():
    view = task_list_view({"tasks": [_task(status="done")]},
                          status="all", now="2026-01-02")
    assert view["text"] == "All tasks: 1 ship report (due 2026-01-01)"


def test_control_future_due_null_status_is_not_overdue():
    view = task_list_view({"tasks": [_task(status=None, due="2026-01-03")]},
                          status="all", now="2026-01-02")
    assert view["text"] == "All tasks: 1 ship report (due 2026-01-03)"


def test_control_overdue_filter_already_includes_null_status():
    tasks = [_task(status=None), _task(task_id=2, status="done")]
    view = task_list_view({"tasks": tasks}, status="all", due="overdue",
                          now="2026-01-02")
    assert view["count"] == 1
    assert view["text"] == (
        "All tasks (due overdue): 1 ship report (due 2026-01-01, overdue)")
