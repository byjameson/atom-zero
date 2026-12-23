"""Hidden tests for briefing._task_overdue status normalization.

Defect: _task_overdue() tested task.get("status", "open") == "open". A task
whose status key is present but null (or empty) is treated as open everywhere
else in briefing.py (_open_tasks, task_list_view, search_tasks,
build_briefing all use str(task.get("status", "open") or "open")), but
_task_overdue treated it as not open, so CSV and Markdown task exports
reported overdue=false/no for an open overdue task.
"""
from __future__ import annotations

from atomzero.briefing import (
    _task_overdue,
    render_task_list_csv,
    render_task_list_markdown,
    task_list_view,
)


def _task(status="open"):
    task = {"id": 1, "text": "ship report", "due": "2026-01-01"}
    if status != "missing":
        task["status"] = status
    return task


def test_null_status_overdue_task_is_overdue():
    assert _task_overdue(_task(None), "2026-01-02") is True


def test_empty_status_overdue_task_is_overdue():
    assert _task_overdue(_task(""), "2026-01-02") is True


def test_missing_status_overdue_task_is_overdue():
    assert _task_overdue(_task("missing"), "2026-01-02") is True


def test_explicit_open_overdue_task_is_overdue():
    assert _task_overdue(_task("open"), "2026-01-02") is True


def test_done_task_is_not_overdue():
    assert _task_overdue(_task("done"), "2026-01-02") is False


def test_due_today_or_future_is_not_overdue():
    assert _task_overdue(_task(None), "2026-01-01") is False
    future = {"id": 2, "text": "later", "status": None, "due": "2026-01-05"}
    assert _task_overdue(future, "2026-01-02") is False


def test_task_without_due_is_not_overdue():
    assert _task_overdue(
        {"id": 1, "text": "x", "status": None}, "2026-01-02") is False


def test_csv_render_marks_null_status_task_overdue():
    session = {"tasks": [_task(None)]}
    view = task_list_view(session, now="2026-01-02 09:00")
    assert view["count"] == 1
    csv_text = render_task_list_csv(view)
    row = csv_text.strip().splitlines()[-1]
    fields = row.split(",")
    assert fields[0] == "1"
    assert fields[5] == "2026-01-01"
    assert fields[6] == "true"


def test_markdown_render_marks_null_status_task_overdue():
    session = {"tasks": [_task(None)]}
    view = task_list_view(session, now="2026-01-02 09:00")
    markdown = render_task_list_markdown(view)
    row = [line for line in markdown.splitlines()
           if line.startswith("| 1 ")][0]
    assert row.rstrip().endswith("| yes |")


def test_done_task_stays_not_overdue_in_exports():
    session = {"tasks": [_task("done")]}
    view = task_list_view(session, status="all", now="2026-01-02 09:00")
    assert render_task_list_csv(view).strip().splitlines()[-1].endswith(
        "false,,")
    markdown = render_task_list_markdown(view)
    row = [line for line in markdown.splitlines()
           if line.startswith("| 1 ")][0]
    assert row.rstrip().endswith("| no |")
