"""Self-contained hidden tests for reliability timestamp UTC overflow."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from atomzero import reliability


def _min_plus14():
    return datetime.min.replace(tzinfo=timezone(timedelta(hours=14)))


def _max_minus12():
    return datetime.max.replace(tzinfo=timezone(timedelta(hours=-12)))


def test_format_timestamp_min_datetime_offset_raises_value_error():
    with pytest.raises(ValueError, match="UTC date range"):
        reliability._format_timestamp(_min_plus14())


def test_format_timestamp_max_datetime_offset_raises_value_error():
    with pytest.raises(ValueError, match="UTC date range"):
        reliability._format_timestamp(_max_minus12())


def test_format_timestamp_extreme_iso_string_raises_value_error():
    with pytest.raises(ValueError, match="UTC date range"):
        reliability._format_timestamp("0001-01-01T00:00:00+14:00")
    with pytest.raises(ValueError, match="UTC date range"):
        reliability._format_timestamp("9999-12-31T23:59:59-12:00")


def test_add_observation_extreme_datetime_raises_value_error_without_append():
    ledger = []
    with pytest.raises(ValueError, match="UTC date range"):
        reliability.add_observation(
            ledger, "example.org", supported=1, weak=0, unsupported=0,
            now=_min_plus14())
    assert ledger == []


def test_add_observation_extreme_string_raises_value_error_without_append():
    ledger = []
    with pytest.raises(ValueError, match="UTC date range"):
        reliability.add_observation(
            ledger, "example.org", supported=1, weak=0, unsupported=0,
            now="9999-12-31T23:59:59-12:00")
    assert ledger == []


def test_control_utc_offset_naive_and_iso_formatting():
    assert reliability._format_timestamp(
        datetime(2026, 1, 1, tzinfo=timezone.utc)) == "2026-01-01T00:00:00Z"
    assert reliability._format_timestamp(
        datetime(2026, 1, 1, 2, 0,
                 tzinfo=timezone(timedelta(hours=2)))) == (
        "2026-01-01T00:00:00Z")
    assert reliability._format_timestamp(
        datetime(2026, 1, 1, 12, 0, 0, 999)) == "2026-01-01T12:00:00Z"
    assert reliability._format_timestamp("2026-01-01T12:00:00Z") == (
        "2026-01-01T12:00:00Z")
    assert reliability._format_timestamp(
        "2026-01-01T14:00:00+02:00") == "2026-01-01T12:00:00Z"


def test_control_invalid_timestamp_inputs_still_value_error():
    for bad in ("not-a-timestamp", "", 123, "2026-02-30T00:00:00Z"):
        with pytest.raises(ValueError):
            reliability._format_timestamp(bad)


def test_control_normal_add_observation_appends_valid_entry():
    ledger = []
    entry = reliability.add_observation(
        ledger, "example.org", supported=2, weak=1, unsupported=0,
        conflicts=1, now="2026-01-01T12:00:00Z")
    assert entry["at"] == "2026-01-01T12:00:00Z"
    assert entry["claims"] == 3
    assert entry["source_id"] == reliability.source_id("example.org")
    assert ledger == [entry]
    assert reliability.verify(ledger)["ok"] is True


def test_control_invalid_counts_still_rejected_without_append():
    ledger = []
    with pytest.raises(ValueError):
        reliability.add_observation(
            ledger, "example.org", supported=0, weak=0, unsupported=0)
    assert ledger == []
