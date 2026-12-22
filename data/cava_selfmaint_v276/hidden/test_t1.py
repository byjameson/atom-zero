"""Self-contained hidden tests for improvement._format_timestamp UTC overflow."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from atomzero.improvement import (
    _format_timestamp,
    record_decision,
    record_gated_decision,
)

ACTION = {"action_id": "imp-01-unsupported_claims", "kind": "unsupported_claims"}
GATE_OK = {
    "ok": True,
    "summary": {"total": 1, "passed": 1, "failed": 0},
    "method": "allowlisted_evaluation_gate_v1",
}
GATE_FAIL = {
    "ok": False,
    "summary": {"total": 1, "passed": 0, "failed": 1},
    "method": "allowlisted_evaluation_gate_v1",
}
MIN_PLUS14 = datetime.min.replace(tzinfo=timezone(timedelta(hours=14)))
MAX_MINUS12 = datetime.max.replace(tzinfo=timezone(timedelta(hours=-12)))


def test_extreme_min_datetime_raises_value_error():
    with pytest.raises(ValueError):
        _format_timestamp(MIN_PLUS14)


def test_extreme_max_datetime_raises_value_error():
    with pytest.raises(ValueError):
        _format_timestamp(MAX_MINUS12)


def test_extreme_offset_string_raises_value_error():
    with pytest.raises(ValueError):
        _format_timestamp("0001-01-01T00:00:00+14:00")


def test_record_decision_extreme_datetime_raises_without_append():
    ledger = []
    with pytest.raises(ValueError):
        record_decision(ledger, ACTION, "defer", now=MIN_PLUS14)
    assert ledger == []


def test_record_gated_decision_extreme_string_raises_without_append():
    ledger = []
    with pytest.raises(ValueError):
        record_gated_decision(
            ledger, ACTION, "reject", GATE_FAIL,
            now="9999-12-31T23:59:59-12:00")
    assert ledger == []


def test_control_utc_and_offset_and_naive_formatting():
    assert _format_timestamp(
        datetime(2026, 1, 1, tzinfo=timezone.utc)
    ) == "2026-01-01T00:00:00Z"
    assert _format_timestamp(
        datetime(2026, 1, 1, 12, tzinfo=timezone(timedelta(hours=2)))
    ) == "2026-01-01T10:00:00Z"
    assert _format_timestamp(
        datetime(2026, 1, 1, 12, 0, 0, 123456)
    ) == "2026-01-01T12:00:00Z"
    assert _format_timestamp(
        datetime.min
    ) == "0001-01-01T00:00:00Z"


def test_control_iso_strings_and_invalid_string():
    assert _format_timestamp("2026-01-01T12:00:00Z") == "2026-01-01T12:00:00Z"
    assert _format_timestamp("2026-01-01T12:00:00z") == "2026-01-01T12:00:00Z"
    assert _format_timestamp("2026-01-01T12:00:00+02:00") == "2026-01-01T10:00:00Z"
    with pytest.raises(ValueError):
        _format_timestamp("not-a-timestamp")


def test_control_valid_decision_and_gated_decision_append():
    ledger = []
    record = record_decision(
        ledger, ACTION, "defer", note="review", now="2026-01-01T12:00:00Z")
    assert len(ledger) == 1
    assert record["at"] == "2026-01-01T12:00:00Z"
    assert record["decision"] == "defer"
    gate_record = record_gated_decision(
        ledger, ACTION, "approve", GATE_OK, now=datetime(2026, 1, 2, tzinfo=timezone.utc))
    assert len(ledger) == 2
    assert gate_record["gate_ok"] is True
    assert gate_record["gate_passed"] == 1
