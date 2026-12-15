import sys
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.briefing import due_soon_view, overdue_view, task_search_view


def _session():
    soon = (date.today() + timedelta(days=2)).isoformat()
    return {"tasks": [
        {"id": 1, "status": "open", "value": "alpha", "text": "alpha",
         "priority": "high", "due": "2020-01-01", "tags": ["work"]},
        {"id": 2, "status": "open", "value": "beta", "text": "beta",
         "priority": "normal", "due": soon, "tags": []},
        {"id": 3, "status": "done", "value": "gamma", "text": "gamma",
         "priority": "low", "due": "", "tags": []},
    ]}


def _assert_session_clean(session):
    assert all(task["priority"] != "MUT" for task in session["tasks"])
    assert all("leak" not in task["tags"] for task in session["tasks"])


def test_overdue_view_copies_tasks():
    session = _session()
    view = overdue_view(session)
    assert view["overdue_task_count"] == 1
    view["overdue_tasks"][0]["priority"] = "MUT"
    view["open_tasks"][0]["tags"].append("leak")
    _assert_session_clean(session)


def test_due_soon_view_copies_tasks():
    session = _session()
    view = due_soon_view(session)
    assert view["due_soon_count"] == 1
    view["due_soon_tasks"][0]["priority"] = "MUT"
    view["open_tasks"][0]["tags"].append("leak")
    _assert_session_clean(session)


def test_search_view_copies_tasks():
    session = _session()
    view = task_search_view(session, "alpha")
    assert view["count"] == 1
    view["tasks"][0]["priority"] = "MUT"
    view["tasks"][0]["tags"].append("leak")
    _assert_session_clean(session)


def test_view_counts_and_fields_preserved():
    session = _session()
    overdue = overdue_view(session)
    soon = due_soon_view(session)
    search = task_search_view(session, "alpha", priority="high")
    assert overdue["open_task_count"] == 2
    assert overdue["overdue_task_count"] == 1
    assert soon["open_task_count"] == 2
    assert soon["due_soon_count"] == 1
    assert search["count"] == 1
    assert search["tasks"][0]["id"] == 1
    assert search["query"] == "alpha"
