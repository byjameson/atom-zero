"""Hidden tests for priority.score_task aware-now UTC normalization."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from atomzero.priority import rank_tasks, score_task


def _v229_due_record():
    return {"id": "t", "tags": ["due:2026-12-09"], "valid_from": ""}


@pytest.mark.parametrize(("now", "expected_score", "expected_reason"), [
    (datetime(2026, 12, 9, 23, 0,
              tzinfo=timezone(timedelta(hours=-3))), 4.0,
     "overdue:2026-12-09"),
    (datetime(2026, 12, 9, 23, 0,
              tzinfo=timezone(timedelta(hours=-5))), 4.0,
     "overdue:2026-12-09"),
    (datetime(2026, 12, 10, 1, 0,
              tzinfo=timezone(timedelta(hours=3))), 3.5,
     "due:2026-12-09"),
    (datetime(2026, 12, 10, 1, 0,
              tzinfo=timezone(timedelta(hours=5))), 3.5,
     "due:2026-12-09"),
])
def test_due_bucket_is_same_instant_independent_of_timezone(
        now, expected_score, expected_reason):
    result = score_task(_v229_due_record(), now=now)
    assert result["score"] == expected_score
    assert result["reasons"] == [expected_reason]


def test_control_utc_and_naive_behavior_unchanged():
    record = _v229_due_record()
    today = score_task(
        record, now=datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc))
    assert today == {"score": 3.5, "reasons": ["due:2026-12-09"]}
    overdue = score_task(
        record, now=datetime(2026, 12, 10, 2, 0, tzinfo=timezone.utc))
    assert overdue == {"score": 4.0, "reasons": ["overdue:2026-12-09"]}
    naive = score_task(record, now=datetime(2026, 12, 9, 12, 0))
    assert naive == {"score": 3.5, "reasons": ["due:2026-12-09"]}


def test_control_offsets_for_future_and_old_due_dates_are_consistent():
    record = {"id": "t", "tags": ["due:2026-12-20"], "valid_from": ""}
    aware = datetime(2026, 12, 9, 23, 0,
                     tzinfo=timezone(timedelta(hours=-3)))
    utc_equivalent = aware.astimezone(timezone.utc)
    assert score_task(record, now=aware) == score_task(
        record, now=utc_equivalent)
    assert score_task(record, now=aware)["reasons"] == []


def test_control_priority_state_and_age_rules_unchanged():
    now = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
    record = {
        "id": "t", "tags": ["priority:critical", "due:2026-12-09"],
        "valid_from": "2026-12-01T00:00:00", "state": "blocked",
    }
    result = score_task(record, now=now)
    assert "priority:critical" in result["reasons"]
    assert "blocked" in result["reasons"]
    assert "age" in result["reasons"]
    assert "due:2026-12-09" in result["reasons"]


def test_control_rank_tasks_same_instant_order_unchanged():
    aware = datetime(2026, 12, 9, 23, 0,
                     tzinfo=timezone(timedelta(hours=-3)))
    records = [
        _v229_due_record(),
        {"id": "u", "tags": [], "valid_from": ""},
    ]
    ranked_aware = rank_tasks(records, now=aware)
    ranked_utc = rank_tasks(records, now=aware.astimezone(timezone.utc))
    assert [(row["id"], row["score"], row["reasons"])
            for row in ranked_aware] == [
        (row["id"], row["score"], row["reasons"]) for row in ranked_utc]
