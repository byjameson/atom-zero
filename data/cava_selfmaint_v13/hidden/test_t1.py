import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.priority import rank_tasks, score_task


def test_naive_now_overdue_matches_aware():
    record = {
        "id": "r1", "value": "task", "state": "open",
        "tags": ["due:2026-01-01"],
        "valid_from": "2026-01-01T00:00:00",
    }
    naive = score_task(record, now=datetime(2026, 1, 5))
    aware = score_task(
        record, now=datetime(2026, 1, 5, tzinfo=timezone.utc))
    assert isinstance(naive["score"], float)
    assert "overdue:2026-01-01" in naive["reasons"]
    assert naive == aware


def test_rank_tasks_naive_now():
    records = [
        {"id": "a", "value": "low", "state": "open",
         "tags": ["priority:low"], "valid_from": "2020-01-01T00:00:00"},
        {"id": "b", "value": "critical", "state": "open",
         "tags": ["priority:critical"],
         "valid_from": "2020-01-01T00:00:00"},
    ]
    ranked = rank_tasks(records, now=datetime(2026, 1, 5))
    assert [row["value"] for row in ranked] == ["critical", "low"]


def test_default_and_aware_now_still_work():
    record = {
        "id": "r1", "value": "task", "state": "open",
        "tags": ["due:2026-01-10"],
        "valid_from": "2026-01-01T00:00:00",
    }
    assert isinstance(score_task(record)["score"], float)
    result = score_task(
        record, now=datetime(2026, 1, 5, tzinfo=timezone.utc))
    assert result["score"] > 0
