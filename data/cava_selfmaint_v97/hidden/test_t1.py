import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.briefing import build_weekly_review


def test_aware_datetime_generated_uses_host_local_wall_time():
    values = (
        datetime(2025, 12, 31, 23, 30,
                 tzinfo=timezone(timedelta(hours=-12))),
        datetime(2026, 1, 1, 11, 30, tzinfo=timezone.utc),
        datetime(2026, 1, 1, 14, 30,
                 tzinfo=timezone(timedelta(hours=3))),
    )
    expected = values[0].astimezone().strftime("%Y-%m-%d %H:%M")
    for value in values:
        assert value.astimezone().strftime("%Y-%m-%d %H:%M") == expected
        view = build_weekly_review(None, None, None, now=value)
        assert view["generated"] == expected
        assert view["text"].splitlines()[0] == (
            f"Weekly review - {expected} (last 7 days)")


def test_naive_datetime_explicit_string_and_fields_unchanged():
    session = {"tasks": [
        {"id": 1, "text": "open task", "status": "open",
         "due": "2026-03-20", "tags": ["work"]},
    ]}
    naive = build_weekly_review(
        session, None, None, days=7, now=datetime(2026, 3, 15, 9, 5))
    assert naive["generated"] == "2026-03-15 09:05"
    assert naive["text"].splitlines()[0] == (
        "Weekly review - 2026-03-15 09:05 (last 7 days)")
    assert naive["period_days"] == 7
    assert naive["task_counts"]["open"] == 1
    explicit = build_weekly_review(
        session, None, None, days="nope", now="2026-03-15 09:05")
    assert explicit["generated"] == "2026-03-15 09:05"
    assert explicit["period_days"] == 7
    assert explicit["text"].splitlines()[0] == (
        "Weekly review - 2026-03-15 09:05 (last 7 days)")
