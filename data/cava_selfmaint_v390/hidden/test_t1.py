"""Hidden tests for briefing._task_due_label status normalization.

Defect: _task_due_label() tested task.get("status", "open") == "open". A task
whose status key is present but null/empty is treated as open everywhere else
in briefing.py (task_list_view, search_tasks, _task_overdue all normalize with
str(task.get("status", "open") or "open")), but the due label omitted the
" [overdue]" marker used in task search and briefing text views.
"""
from __future__ import annotations

from atomzero.briefing import (
    _task_due_label,
    render_task_search_view,
    task_search_view,
)


def _task(status="missing", due="2026-01-01", task_id=1, text="ship report"):
    task = {"id": task_id, "text": text, "due": due}
    if status != "missing":
        task["status"] = status
    return task


def test_null_status_overdue_task_gets_marker():
    assert _task_due_label(_task(None), "2026-01-02") == (
        " (due 2026-01-01 [overdue])")


def test_empty_status_overdue_task_gets_marker():
    assert _task_due_label(_task(""), "2026-01-02") == (
        " (due 2026-01-01 [overdue])")


def test_missing_status_overdue_task_gets_marker():
    assert _task_due_label(_task("missing"), "2026-01-02") == (
        " (due 2026-01-01 [overdue])")


def test_explicit_open_overdue_task_gets_marker():
    assert _task_due_label(_task("open"), "2026-01-02") == (
        " (due 2026-01-01 [overdue])")


def test_done_task_has_no_overdue_marker():
    assert _task_due_label(_task("done"), "2026-01-02") == (
        " (due 2026-01-01)")


def test_cancelled_task_has_no_overdue_marker():
    assert _task_due_label(_task("cancelled"), "2026-01-02") == (
        " (due 2026-01-01)")


def test_due_today_or_future_has_no_overdue_marker():
    assert _task_due_label(_task(None, due="2026-01-02"), "2026-01-02") == (
        " (due 2026-01-02)")
    assert _task_due_label(_task(None, due="2026-01-05"), "2026-01-02") == (
        " (due 2026-01-05)")


def test_task_without_due_returns_empty_label():
    assert _task_due_label({"id": 1, "text": "x", "status": None}, "2026-01-02") == ""
    assert _task_due_label({"id": 1, "text": "x", "status": None,
                            "due": "  "}, "2026-01-02") == ""


def test_search_view_marks_null_status_overdue_task():
    session = {"tasks": [_task(None)]}
    view = task_search_view(session, "ship", status="all",
                            now="2026-01-02 09:00")
    assert view["count"] == 1
    rendered = render_task_search_view(view)
    assert "ship report (due 2026-01-01 [overdue])" in rendered


def test_search_view_done_task_is_not_marked_overdue():
    session = {"tasks": [_task("done")]}
    view = task_search_view(session, "ship", status="all",
                            now="2026-01-02 09:00")
    assert view["count"] == 1
    rendered = render_task_search_view(view)
    assert "ship report (due 2026-01-01)" in rendered
    assert "[overdue]" not in rendered
