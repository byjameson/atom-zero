import copy
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.briefing import due_soon_view

NOW = "2026-12-15"


def _session():
    return {"tasks": [
        {"id": 1, "text": "missing status soon", "due": "2026-12-17",
         "tags": ["home"]},
        {"id": 2, "text": "done soon", "status": "done",
         "due": "2026-12-17", "tags": ["done"]},
        {"id": 3, "text": "open soon", "status": "open",
         "due": "2026-12-18", "tags": ["work"]},
        {"id": 4, "text": "open later", "status": "open",
         "due": "2026-12-30", "tags": ["work"]},
        {"id": 5, "text": "open no due", "status": "open"},
    ]}


def test_due_soon_includes_missing_status():
    view = due_soon_view(_session(), days=7, now=NOW)
    assert view["due_soon_count"] == 2
    assert [task["id"] for task in view["due_soon_tasks"]] == [1, 3]
    assert "missing status soon" in {
        task["text"] for task in view["due_soon_tasks"]}


def test_open_pool_includes_missing_status():
    view = due_soon_view(_session(), days=7, now=NOW)
    assert view["open_task_count"] == 4
    assert [task["id"] for task in view["open_tasks"]] == [1, 3, 4, 5]


def test_done_excluded_and_purity():
    session = _session()
    before = copy.deepcopy(session)
    first = due_soon_view(session, days=7, now=NOW)
    second = due_soon_view(session, days=7, now=NOW)
    assert first == second
    assert session == before
    ids = [task["id"] for task in first["open_tasks"]]
    assert 2 not in ids
    assert 2 not in [task["id"] for task in first["due_soon_tasks"]]


def test_window_tag_and_sort_unchanged():
    session = _session()
    work = due_soon_view(session, days=7, now=NOW, tag="#work")
    assert work["tag"] == "work"
    assert [task["id"] for task in work["open_tasks"]] == [3, 4]
    assert [task["id"] for task in work["due_soon_tasks"]] == [3]
    short = due_soon_view(session, days=1, now=NOW)
    assert short["window_end"] == "2026-12-16"
    assert short["due_soon_count"] == 0
    assert short["weights_changed"] is False
    assert "generated" in short
