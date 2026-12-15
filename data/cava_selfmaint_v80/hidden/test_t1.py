import sys
from datetime import date, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.temporal import parse_date


def _expected_local_date(value):
    candidate = value[:-1] + "+00:00" if value.endswith(("Z", "z")) else value
    return datetime.fromisoformat(candidate).astimezone().date()


def test_offset_and_z_datetime_strings_use_local_calendar_date():
    values = (
        "2026-01-01T00:30:00+14:00",
        "2025-12-31T23:30:00-12:00",
        "2025-12-31T23:30:00.123456Z",
        "2025-12-31T23:30:00.123456z",
    )
    for value in values:
        assert parse_date(value) == _expected_local_date(value)


def test_date_naive_and_invalid_strings_keep_behavior():
    assert parse_date("2026-03-15") == date(2026, 3, 15)
    assert parse_date("2026-03-15T12:34:56") == date(2026, 3, 15)
    try:
        parse_date("not-a-date")
    except ValueError:
        pass
    else:
        raise AssertionError("invalid date string must raise ValueError")
