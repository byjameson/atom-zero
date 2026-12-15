import copy
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.briefing import build_weekly_review

NOW = "2026-11-22 09:00"


class FakeDocs:
    def __init__(self):
        self.rows = [
            {"source": "old.txt", "title": "Old",
             "created": "2026-11-18T10:00:00"},
            {"source": "older.txt", "title": "Older",
             "created": "2026-11-01T10:00:00"},
        ]

    def sources(self):
        return self.rows

    def chunks(self, limit=500):
        return []


def _session():
    return {"tasks": [
        {"id": 1, "text": "open task", "status": "open"},
        {"id": 2, "text": "recent done", "status": "done",
         "completed": "2026-11-18T10:00:00",
         "tags": ["work"]},
        {"id": 3, "text": "old done", "status": "done",
         "completed": "2026-11-01T10:00:00",
         "tags": ["archive"]},
    ]}


def test_now_controls_completed_recent():
    review = build_weekly_review(_session(), None, None,
                                 days=7, now=NOW)
    assert review["task_counts"]["completed_recent"] == 1
    assert [task["id"] for task in review["completed_tasks"]] == [2]
    assert [task["id"] for task in review["completed_undated"]] == []


def test_now_controls_recent_sources():
    docs = FakeDocs()
    review = build_weekly_review(_session(), None, docs,
                                 days=7, now=NOW)
    assert review["recent_source_count"] == 1
    assert [item["source"] for item in review["recent_sources"]] == ["old.txt"]


def test_purity_and_idempotence():
    session = _session()
    docs = FakeDocs()
    session_before = copy.deepcopy(session)
    rows_before = copy.deepcopy(docs.rows)
    first = build_weekly_review(session, None, docs, days=7, now=NOW)
    second = build_weekly_review(session, None, docs, days=7, now=NOW)
    assert first == second
    assert session == session_before
    assert docs.rows == rows_before


def test_window_and_outputs_unchanged():
    session = _session()
    session["tasks"].append(
        {"id": 4, "text": "due soon", "status": "open",
         "due": "2026-11-25"})
    session["tasks"].append(
        {"id": 5, "text": "overdue", "status": "open",
         "due": "2026-11-20"})
    review = build_weekly_review(session, None, None, days=7, now=NOW)
    assert review["task_counts"]["open"] == 3
    assert review["overdue_task_count"] == 1
    assert review["due_soon_count"] == 1
    assert review["weights_changed"] is False
    assert review["period_days"] == 7
    assert "generated" in review
    assert "Weekly review - 2026-11-22 09:00" in review["text"]
