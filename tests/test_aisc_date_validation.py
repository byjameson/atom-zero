import pytest

from atomzero import aisc_spec


def test_iso_date_requires_a_plain_string():
    assert aisc_spec._iso_date(
        "2026-01-01", "calibration_date") == "2026-01-01"
    for value in (20260101, "2026-W01-1", "2026-1-1"):
        with pytest.raises(ValueError):
            aisc_spec._iso_date(value, "calibration_date")
