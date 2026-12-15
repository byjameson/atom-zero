import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero import aisc_spec


def _expected_local_date(value):
    candidate = value[:-1] + "+00:00" if value.endswith(("Z", "z")) else value
    return datetime.fromisoformat(candidate).astimezone().date().isoformat()


def test_default_generated_on_converts_aware_created_to_local_date():
    values = {"calibration_date": "2026-11-23"}
    created_values = (
        "2026-01-01T00:30:00+14:00",
        "2025-12-31T23:30:00-12:00",
        "2025-12-31T23:30:00.123456Z",
        "2025-12-31T23:30:00.123456z",
    )
    for created in created_values:
        assert aisc_spec._default_generated_on(
            {"created": created}, values) == _expected_local_date(created)


def test_default_generated_on_keeps_date_naive_and_invalid_behavior():
    values = {"calibration_date": "2026-11-23"}
    assert aisc_spec._default_generated_on(
        {"created": "2026-11-23"}, values) == "2026-11-23"
    assert aisc_spec._default_generated_on(
        {"created": "2026-11-23T18:54:31"}, values) == "2026-11-23"
    assert aisc_spec._default_generated_on(
        {"created": "not-a-date"}, values) == "2026-11-23"
    assert aisc_spec._default_generated_on({}, values) == "2026-11-23"
