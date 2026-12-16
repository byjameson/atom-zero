import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.temporal import parse_date


def test_aware_datetime_uses_host_local_calendar_date():
    values = (
        datetime(2025, 12, 31, 23, 30,
                 tzinfo=timezone(timedelta(hours=-12))),
        datetime(2026, 1, 1, 11, 30, tzinfo=timezone.utc),
        datetime(2026, 1, 1, 14, 30,
                 tzinfo=timezone(timedelta(hours=3))),
    )
    expected = values[0].astimezone().date()
    for value in values:
        assert value.astimezone().date() == expected
        assert parse_date(value) == expected


def test_naive_datetime_date_and_string_behavior_unchanged():
    assert parse_date(datetime(2026, 3, 15, 9, 5)) == date(2026, 3, 15)
    assert parse_date(date(2026, 3, 15)) == date(2026, 3, 15)
    assert parse_date("2026-03-15") == date(2026, 3, 15)
    assert parse_date("2026-03-15T09:05:00") == date(2026, 3, 15)
