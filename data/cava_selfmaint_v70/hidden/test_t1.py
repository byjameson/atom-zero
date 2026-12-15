import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.priority import score_task


def test_trailing_z_and_offset_valid_from_get_age_bonus():
    now = datetime(2026, 12, 9, tzinfo=timezone.utc)
    naive = score_task(
        {"id": "t", "tags": [], "valid_from": "2026-11-01T00:00:00"},
        now=now)
    for value in ("2026-11-01T00:00:00Z",
                  "2026-11-01T00:00:00+00:00",
                  "2026-11-01T00:00:00.000000Z"):
        result = score_task(
            {"id": "t", "tags": [], "valid_from": value}, now=now)
        assert result["score"] == naive["score"]
        assert "age" in result["reasons"]


def test_invalid_valid_from_stays_ignored():
    now = datetime(2026, 12, 9, tzinfo=timezone.utc)
    result = score_task(
        {"id": "t", "tags": [], "valid_from": "not-a-date"}, now=now)
    assert result["score"] == 2.0
    assert result["reasons"] == []
