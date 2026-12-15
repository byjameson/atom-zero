import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.briefing import _task_recent


def test_aware_timestamp_is_converted_before_comparison():
    cutoff = datetime(2026, 12, 9, 12, 0)
    value = "2026-12-09T00:00:00-12:00"
    expected = datetime.fromisoformat(value).astimezone().replace(
        tzinfo=None) >= cutoff
    assert _task_recent(value, cutoff) is expected


def test_naive_and_invalid_values_still_work():
    cutoff = datetime(2026, 12, 9, 12, 0)
    assert _task_recent("2026-12-09T13:00:00", cutoff) is True
    assert _task_recent("2026-12-09T11:00:00", cutoff) is False
    assert _task_recent("not-a-date", cutoff) is False
    assert _task_recent("", cutoff) is False
