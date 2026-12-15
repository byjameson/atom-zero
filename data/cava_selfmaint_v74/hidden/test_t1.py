import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.priority import rank_tasks

NOW = datetime(2026, 12, 4, tzinfo=timezone.utc)


def test_rank_tasks_orders_same_score_by_valid_from_instant():
    records = [
        {"id": "newer", "tags": [],
         "valid_from": "2026-12-03T00:00:00-05:00"},
        {"id": "older", "tags": [],
         "valid_from": "2026-12-03T00:00:00Z"},
    ]
    ranked = rank_tasks(records, now=NOW)
    assert [row["id"] for row in ranked] == ["older", "newer"]


def test_rank_tasks_equivalent_instants_tie_break_by_id():
    records = [
        {"id": "b", "tags": [],
         "valid_from": "2026-12-03T02:00:00+02:00"},
        {"id": "a", "tags": [],
         "valid_from": "2026-12-03T00:00:00Z"},
    ]
    ranked = rank_tasks(records, now=NOW)
    assert [row["id"] for row in ranked] == ["a", "b"]


def test_rank_tasks_tolerates_missing_or_invalid_valid_from():
    records = [
        {"id": "missing", "tags": []},
        {"id": "bad", "tags": [], "valid_from": "not-a-date"},
        {"id": "ok", "tags": [], "valid_from": "2026-12-03T00:00:00"},
    ]
    ranked = rank_tasks(records, now=NOW)
    assert {row["id"] for row in ranked} == {"missing", "bad", "ok"}
