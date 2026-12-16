import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.freshness import _resolve_now


def test_aware_datetime_uses_host_local_calendar_date():
    # All three values are the same instant 2026-01-01 11:30 UTC.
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
        assert _resolve_now(value) == expected


def test_naive_date_and_string_now_behavior_unchanged():
    assert _resolve_now(datetime(2026, 3, 15, 23, 30)) == date(2026, 3, 15)
    assert _resolve_now(date(2026, 3, 15)) == date(2026, 3, 15)
    assert _resolve_now("2026-03-15") == date(2026, 3, 15)
    assert _resolve_now("2026-03-15T12:34:56") == date(2026, 3, 15)
    aware = "2026-01-01T00:30:00+14:00"
    candidate = aware[:-1] + "+00:00" if aware.endswith(("Z", "z")) else aware
    assert _resolve_now(aware) == (
        datetime.fromisoformat(candidate).astimezone().date())
    try:
        _resolve_now("not-a-date")
    except ValueError:
        pass
    else:
        raise AssertionError("invalid now string must raise ValueError")
