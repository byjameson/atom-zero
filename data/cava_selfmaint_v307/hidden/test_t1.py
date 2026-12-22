"""Hidden tests for escalation._format_timestamp UTC range overflow.

Defect: aware datetimes or offset ISO strings near the year boundary make
``astimezone(timezone.utc)`` overflow, leaking OverflowError/OSError instead
of the ValueError contract used by improvement/reliability formatting.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from atomzero.escalation import _format_timestamp, record_escalation

DECISION = {
    "route": "local",
    "reason_code": "local_confident",
    "external_call": False,
    "auto_apply": False,
    "weights_changed": False,
}


@pytest.mark.parametrize("value", [
    "0001-01-01T00:00:00+14:00",
    "0001-01-01T00:00:00+05:30",
])
def test_year_one_positive_offset_raises_value_error(value):
    with pytest.raises(ValueError):
        _format_timestamp(value)


@pytest.mark.parametrize("value", [
    "9999-12-31T23:59:59-14:00",
    "9999-12-31T23:59:59-05:30",
])
def test_year_9999_negative_offset_raises_value_error(value):
    with pytest.raises(ValueError):
        _format_timestamp(value)


def test_aware_datetime_underflow_raises_value_error():
    stamp = datetime(1, 1, 1, tzinfo=timezone(timedelta(hours=14)))
    with pytest.raises(ValueError):
        _format_timestamp(stamp)


def test_aware_datetime_overflow_raises_value_error():
    stamp = datetime(9999, 12, 31, 23, 59, 59,
                     tzinfo=timezone(timedelta(hours=-14)))
    with pytest.raises(ValueError):
        _format_timestamp(stamp)


def test_overflow_error_message_reports_supported_range():
    with pytest.raises(ValueError,
                       match="outside the supported UTC date range"):
        _format_timestamp("0001-01-01T00:00:00+14:00")


def test_record_escalation_overflow_keeps_ledger_unchanged():
    ledger = []
    with pytest.raises(ValueError):
        record_escalation(
            ledger, DECISION, outcome="success",
            now="0001-01-01T00:00:00+14:00")
    assert ledger == []


def test_control_utc_z_and_lowercase_z_are_canonical():
    assert _format_timestamp("2026-01-01T00:00:00Z") == "2026-01-01T00:00:00Z"
    assert _format_timestamp("2026-01-01T00:00:00z") == "2026-01-01T00:00:00Z"


def test_control_naive_datetime_is_utc():
    assert _format_timestamp(datetime(2026, 1, 1, 12, 30, 0)) == (
        "2026-01-01T12:30:00Z")


def test_control_aware_datetime_converts_to_utc():
    stamp = datetime(2026, 1, 1, 3, 0, 0,
                     tzinfo=timezone(timedelta(hours=3)))
    assert _format_timestamp(stamp) == "2026-01-01T00:00:00Z"


def test_control_offset_string_converts_to_utc():
    assert _format_timestamp("2026-01-01T03:00:00+03:00") == (
        "2026-01-01T00:00:00Z")


def test_control_invalid_inputs_raise_value_error():
    for value in ("", "not-a-date", 123):
        with pytest.raises(ValueError):
            _format_timestamp(value)


def test_control_record_escalation_valid_event():
    ledger = []
    event = record_escalation(
        ledger, DECISION, outcome="success",
        now="2026-01-01T03:00:00+03:00")
    assert event["at"] == "2026-01-01T00:00:00Z"
    assert event["growth_event"] == ""
    assert ledger == [event]
