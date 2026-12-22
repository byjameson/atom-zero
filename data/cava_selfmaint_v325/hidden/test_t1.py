"""Hidden tests for proactive._parse_datetime out-of-range timezone offsets.

Defect: _parse_datetime caught only ValueError around _as_local(...), so an
ISO timestamp whose timezone conversion pushes the local date outside
datetime's supported range (for example year 0001 with +05:00 or year 9999
with -05:00) leaked OverflowError instead of returning None.
"""
from __future__ import annotations

from datetime import date, datetime, timezone

import pytest

from atomzero import proactive

EXTREME = [
    "0001-01-01T00:00:00+14:00",
    "0001-01-01T00:00:00+05:00",
    "9999-12-31T23:59:59-05:00",
    "9999-12-31T23:59:59-12:00",
    "0001-01-01T00:00:00+23:59",
]


@pytest.mark.parametrize("value", EXTREME)
def test_parse_datetime_extreme_offset_returns_none(value):
    assert proactive._parse_datetime(value) is None


def test_last_at_treats_extreme_timestamp_as_missing():
    assert proactive._last_at(
        {"last_at": "0001-01-01T00:00:00+05:00"}) is None


def test_has_timing_ignores_extreme_timestamp():
    assert proactive._has_timing(
        {"last_at": "9999-12-31T23:59:59-05:00"}) is False


def test_count_today_ignores_extreme_last_at():
    moment = datetime(2026, 1, 1, 12, 0)
    state = {"last_at": "0001-01-01T00:00:00+05:00", "count": 4}
    assert proactive._count_today(state, moment) == 0


def test_should_initiate_with_extreme_now_falls_back_safely():
    decision = proactive.should_initiate(
        {}, now="0001-01-01T00:00:00+05:00")
    assert decision["due"] is False
    assert decision["blocked_by"] == "disabled"


def test_parse_datetime_naive_iso_string_unchanged():
    assert proactive._parse_datetime(
        "2026-12-22T10:30:00") == datetime(2026, 12, 22, 10, 30, 0)


def test_parse_datetime_space_separated_fallback_unchanged():
    assert proactive._parse_datetime(
        "2026-12-22 10:30") == datetime(2026, 12, 22, 10, 30)


def test_parse_datetime_utc_z_string_uses_local_time():
    expected = datetime.fromisoformat(
        "2026-12-22T10:30:00+00:00").astimezone().replace(tzinfo=None)
    assert proactive._parse_datetime("2026-12-22T10:30:00Z") == expected


def test_parse_datetime_aware_datetime_object_uses_local_time():
    value = datetime(2026, 12, 22, 10, 30, tzinfo=timezone.utc)
    assert proactive._parse_datetime(
        value) == value.astimezone().replace(tzinfo=None)


def test_parse_datetime_date_and_epoch_controls():
    assert proactive._parse_datetime(
        date(2026, 12, 22)) == datetime(2026, 12, 22, 0, 0)
    assert proactive._parse_datetime(0) == datetime.fromtimestamp(0.0)
    assert proactive._parse_datetime(
        "1700000000") == datetime.fromtimestamp(1700000000.0)


def test_parse_datetime_invalid_values_return_none():
    assert proactive._parse_datetime(None) is None
    assert proactive._parse_datetime(True) is None
    assert proactive._parse_datetime("not-a-date") is None
    assert proactive._parse_datetime(10 ** 400) is None
