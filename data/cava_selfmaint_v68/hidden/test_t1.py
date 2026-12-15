import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.briefing import _source_recent


def test_old_aware_source_is_not_recent():
    cutoff_ts = datetime(2026, 12, 9, 10, 0).timestamp()
    assert _source_recent(
        {"created": "2020-01-01T00:00:00Z"}, cutoff_ts) is False
    assert _source_recent(
        {"created": "2020-01-01T00:00:00+02:00"}, cutoff_ts) is False


def test_fresh_aware_naive_and_missing_sources():
    cutoff_ts = datetime(2026, 12, 9, 10, 0).timestamp()
    fresh = datetime.fromtimestamp(cutoff_ts + 3600).astimezone().isoformat()
    assert _source_recent({"created": fresh}, cutoff_ts) is True
    assert _source_recent(
        {"created": "2026-12-09T11:00:00"}, cutoff_ts) is True
    assert _source_recent({}, cutoff_ts) is True
    assert _source_recent(
        {"created": "not-a-date"}, cutoff_ts) is True
