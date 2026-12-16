import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.briefing import _today_from_now, overdue_view


def _same_instant_values():
    # All three values are the same instant 2026-01-01 11:30 UTC.
    return (
        datetime(2025, 12, 31, 23, 30,
                 tzinfo=timezone(timedelta(hours=-12))),
        datetime(2026, 1, 1, 11, 30, tzinfo=timezone.utc),
        datetime(2026, 1, 1, 14, 30,
                 tzinfo=timezone(timedelta(hours=3))),
    )


def test_aware_datetime_uses_host_local_calendar_date():
    values = _same_instant_values()
    expected = values[0].astimezone().date().isoformat()
    for value in values:
        assert value.astimezone().date().isoformat() == expected
        assert _today_from_now(value) == expected


def test_overdue_view_today_uses_local_calendar_date_for_aware_now():
    values = _same_instant_values()
    expected = values[0].astimezone().date().isoformat()
    for value in values:
        assert overdue_view({"tasks": []}, now=value)["today"] == expected


def test_naive_and_string_behavior_unchanged():
    assert _today_from_now(datetime(2026, 3, 15, 23, 30)) == "2026-03-15"
    assert _today_from_now("2026-03-15") == "2026-03-15"
    assert _today_from_now("2026-03-15T12:34:56") == "2026-03-15"
    assert _today_from_now("not-a-date") == date.today().isoformat()
