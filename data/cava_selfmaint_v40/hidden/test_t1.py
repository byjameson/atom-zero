import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.briefing import task_list_view


def _session():
    return {"tasks": [
        {"id": 1, "status": "open", "value": "alpha",
         "priority": "normal", "due": "", "tags": ["work"]},
        {"id": 2, "status": "open", "value": "beta",
         "priority": "high", "due": "2026-01-02", "tags": []},
        {"id": 3, "status": "done", "value": "gamma",
         "priority": "low", "due": "", "tags": ["home"]},
    ]}


def test_view_tasks_are_independent_of_session():
    session = _session()
    view = task_list_view(session, status="open")
    assert view["count"] == 2
    view["tasks"][0]["priority"] = "HIGH"
    view["tasks"][0]["tags"].append("leak")
    stored = next(task for task in session["tasks"]
                  if task["id"] == view["tasks"][0]["id"])
    assert stored["priority"] != "HIGH"
    assert "leak" not in stored["tags"]


def test_view_filters_and_shape_preserved():
    session = _session()
    view = task_list_view(session, status="open", priority="high")
    assert view["count"] == 1
    assert view["tasks"][0]["id"] == 2
    assert view["heading"].startswith("Open tasks")
    assert "[high]" in view["text"]
    assert set(view) == {"generated", "status", "due", "priority", "tag",
                         "sort", "count", "heading", "tasks", "text",
                         "weights_changed"}


def test_view_sort_preserved():
    session = _session()
    view = task_list_view(session, status="all", sort="priority")
    assert [task["id"] for task in view["tasks"]] == [2, 1, 3]
