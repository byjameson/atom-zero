import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.briefing import build_weekly_review


def _session():
    return {"tasks": [{
        "id": 1, "text": "t", "status": "done",
        "completed": "2026-12-09T12:00:00",
    }]}


def test_equivalent_aware_now_values_agree():
    a = datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)
    b = datetime(2026, 12, 16, 13, 0, tzinfo=timezone(timedelta(hours=3)))
    ra = build_weekly_review(_session(), None, None, days=7, now=a)
    rb = build_weekly_review(_session(), None, None, days=7, now=b)
    assert ra["task_counts"] == rb["task_counts"]
    assert ra["task_counts"]["completed_recent"] == (
        rb["task_counts"]["completed_recent"])


def test_weekly_review_accepts_naive_now():
    now = datetime(2026, 12, 16, 10, 0)
    result = build_weekly_review(_session(), None, None, days=7, now=now)
    assert "task_counts" in result
