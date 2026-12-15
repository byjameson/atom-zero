import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.briefing import task_list_view

NOW = "2026-12-15"


def _session():
    return {
        "tasks": [
            {"id": 1, "text": "missing status overdue",
             "due": "2026-12-01", "tags": ["home"]},
            {"id": 2, "text": "done overdue", "status": "done",
             "due": "2026-12-01", "tags": ["done"]},
            {"id": 3, "text": "open future", "status": "open",
             "due": "2026-12-20", "tags": ["work"]},
            {"id": 4, "text": "open overdue", "status": "open",
             "due": "2026-12-10", "tags": ["work"]},
            {"id": 5, "text": "open no due", "status": "open"},
        ]
    }


def test_overdue_all_includes_missing_status():
    view = task_list_view(
        _session(), status="all", due="overdue", now=NOW)
    assert view["count"] == 2
    assert [task["id"] for task in view["tasks"]] == [1, 4]
    assert "missing status overdue" in view["text"]


def test_overdue_open_includes_missing_status():
    view = task_list_view(
        _session(), status="open", due="overdue", now=NOW)
    assert view["count"] == 2
    assert [task["id"] for task in view["tasks"]] == [1, 4]


def test_purity_and_idempotence():
    session = _session()
    before = json.dumps(session, sort_keys=True)
    first = task_list_view(
        session, status="all", due="overdue", priority="all",
        sort="priority", now=NOW)
    second = task_list_view(
        session, status="all", due="overdue", priority="all",
        sort="priority", now=NOW)
    assert first == second
    assert json.dumps(session, sort_keys=True) == before
    task_list_view(session, status="open", due="week", tag="work", now=NOW)
    assert json.dumps(session, sort_keys=True) == before


def test_existing_filters_unchanged():
    session = _session()
    done = task_list_view(session, status="done", now=NOW)
    assert done["count"] == 1
    assert done["tasks"][0]["id"] == 2
    today = task_list_view(
        session, status="all", due="week", now=NOW)
    assert today["count"] == 1
    assert today["tasks"][0]["id"] == 3
    work = task_list_view(
        session, status="all", tag="#work", sort="priority", now=NOW)
    assert work["tag"] == "work"
    assert [task["id"] for task in work["tasks"]] == [4, 3]
    assert work["weights_changed"] is False
    assert "generated" in work
