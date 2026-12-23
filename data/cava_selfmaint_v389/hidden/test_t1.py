"""Hidden tests for escalation.summarize_growth lowercase-z timestamps.

Defect: summarize_growth() parsed event["at"] with datetime.fromisoformat(
str(...).replace("Z", "+00:00")), which only handles uppercase Z. The event
validator and _format_timestamp accept lowercase z as UTC, so such a valid
event fell into the ValueError fallback key (1, 0.0, raw), outranked every
normal (0, timestamp, "") key, and returned the raw unnormalized timestamp as
last_at instead of the latest instant in normalized UTC Z form.
"""
from __future__ import annotations

from datetime import datetime, timezone

from atomzero.escalation import decide, record_escalation, summarize_growth

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


def _base_event():
    decision = decide({"kind": "answer", "confidence": 0.9,
                       "privacy": "public"}, policy={})
    return dict(record_escalation([], decision, outcome="success", now=NOW))


def _ledger(*at_values):
    rows = []
    for at in at_values:
        row = _base_event()
        row["at"] = at
        rows.append(row)
    return rows


def test_lowercase_z_single_event_is_normalized():
    assert summarize_growth(_ledger("2026-01-01T00:00:00z"))["last_at"] == (
        "2026-01-01T00:00:00Z")


def test_lowercase_z_before_later_uppercase_z():
    result = summarize_growth(_ledger(
        "2026-01-01T00:00:00z", "2026-01-01T01:00:00Z"))
    assert result["last_at"] == "2026-01-01T01:00:00Z"


def test_lowercase_z_after_earlier_uppercase_z():
    result = summarize_growth(_ledger(
        "2026-01-01T00:00:00Z", "2026-01-01T01:00:00z"))
    assert result["last_at"] == "2026-01-01T01:00:00Z"


def test_lowercase_z_fractional_seconds_is_normalized():
    result = summarize_growth(_ledger("2026-01-01T00:00:00.500000z"))
    assert result["last_at"] == "2026-01-01T00:00:00.500000Z"


def test_lowercase_z_latest_among_mixed_case_z_events():
    result = summarize_growth(_ledger(
        "2026-01-01T08:00:00z",
        "2026-01-01T09:00:00Z",
        "2026-01-01T10:00:00z"))
    assert result["last_at"] == "2026-01-01T10:00:00Z"


def test_all_lowercase_z_events_pick_latest_instant():
    result = summarize_growth(_ledger(
        "2026-01-01T11:00:00z", "2026-01-01T12:30:00z"))
    assert result["last_at"] == "2026-01-01T12:30:00Z"


def test_lowercase_z_with_offset_normalizes_to_utc():
    result = summarize_growth(_ledger(
        "2026-01-01T12:00:00+02:00", "2026-01-01T11:00:00z"))
    assert result["last_at"] == "2026-01-01T11:00:00Z"


def test_lowercase_z_does_not_change_counts():
    result = summarize_growth(_ledger(
        "2026-01-01T00:00:00z", "2026-01-01T01:00:00Z"))
    assert result["total"] == 2
    assert result["routes"]["local"] == 2
    assert result["parameter_growth"] == 0
    assert result["weights_changed"] is False


def test_control_uppercase_z_and_offsets_unchanged():
    result = summarize_growth(_ledger(
        "2026-01-01T10:00:00+02:00", "2026-01-01T09:00:00Z"))
    assert result["last_at"] == "2026-01-01T09:00:00Z"
    result = summarize_growth(_ledger(
        "2026-01-01T09:00:00Z", "2026-01-01T12:00:00+02:00"))
    assert result["last_at"] == "2026-01-01T10:00:00Z"


def test_control_empty_ledger_last_at_empty():
    assert summarize_growth([])["last_at"] == ""
