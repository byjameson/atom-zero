import sys
from datetime import date, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.briefing import _today_from_now


def _expected_local_date(value):
    candidate = value[:-1] + "+00:00" if value.endswith(("Z", "z")) else value
    return datetime.fromisoformat(candidate).astimezone().date().isoformat()


def test_offset_and_z_now_strings_use_local_calendar_date():
    values = (
        "2026-01-01T00:30:00+14:00",
        "2025-12-31T23:30:00-12:00",
        "2025-12-31T23:30:00.123456Z",
        "2025-12-31T23:30:00.123456z",
    )
    for value in values:
        assert _today_from_now(value) == _expected_local_date(value)


def test_date_naive_and_invalid_now_strings_keep_behavior():
    assert _today_from_now("2026-03-15") == "2026-03-15"
    assert _today_from_now("2026-03-15T12:34:56") == "2026-03-15"
    assert _today_from_now("not-a-date") == date.today().isoformat()
