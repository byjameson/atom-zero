import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.priority import overdue_tasks

NOW = datetime(2026, 2, 1, tzinfo=timezone.utc)


def test_due_before_now_sorted():
    records = [
        {"id": "r3", "value": "late", "state": "open",
         "tags": ["due:2026-01-20"]},
        {"id": "r1", "value": "early", "state": "open",
         "tags": ["due:2026-01-10"]},
        {"id": "r2", "value": "today", "state": "open",
         "tags": ["due:2026-02-01"]},
        {"id": "r4", "value": "future", "state": "open",
         "tags": ["due:2026-03-01"]},
        {"id": "r5", "value": "none", "state": "open"},
    ]
    assert overdue_tasks(records, NOW) == ["early", "late"]


def test_json_tags_tie_and_invalid():
    records = [
        {"id": "b", "value": "second", "tags": '["due:2026-01-15"]'},
        {"id": "a", "value": "first",
         "tags": ["due:bad", "due:2026-01-15"]},
        {"id": "c", "value": "ignored", "tags": ["due:not-a-date"]},
    ]
    assert overdue_tasks(records, NOW) == ["first", "second"]


def test_empty():
    assert overdue_tasks([], NOW) == []
