import sys
from datetime import date, datetime, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero import proactive


def _expected_local_date(value):
    text = value.strip()
    candidate = text[:-1] + "+00:00" if text.endswith(("Z", "z")) else text
    return datetime.fromisoformat(candidate).astimezone().date()


def test_offset_and_z_due_datetime_strings_use_local_calendar_date():
    values = (
        "2026-01-01T00:30:00+14:00",
        "2025-12-31T23:30:00-12:00",
        "2025-12-31T23:30:00.123456Z",
        "2025-12-31T23:30:00.123456z",
    )
    for value in values:
        assert proactive._parse_due_date(value) == _expected_local_date(value)


def test_public_build_candidate_uses_local_due_date():
    raw = "2026-01-01T00:30:00+14:00"
    expected = _expected_local_date(raw)
    moment = datetime.combine(expected, time(12, 0))
    session = {"tasks": [{
        "id": 1,
        "text": "Submit report",
        "status": "open",
        "due": raw,
    }]}
    candidate = proactive.build_candidate(session, now=moment)
    assert candidate["due"] is True
    assert candidate["reason"] == proactive.REASON_DUE_TODAY


def test_date_only_naive_and_invalid_due_strings_keep_behavior():
    assert proactive._parse_due_date("2026-03-15") == date(2026, 3, 15)
    assert proactive._parse_due_date(" 2026-03-15 ") == date(2026, 3, 15)
    assert proactive._parse_due_date("2026-03-15T12:34:56") == date(2026, 3, 15)
    assert proactive._parse_due_date("not-a-date") is None
    assert proactive._parse_due_date(date(2026, 3, 15)) == date(2026, 3, 15)
    naive = datetime(2026, 3, 15, 23, 30)
    assert proactive._parse_due_date(naive) == date(2026, 3, 15)
