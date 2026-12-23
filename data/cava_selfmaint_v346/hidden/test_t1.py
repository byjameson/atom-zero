"""Hidden tests for numeric_router._durations pure-hour handling.

Defect: _durations() used _DURATION_RE, whose hours group was optional but
whose minutes component was mandatory. Durations written only in hours
("2 hours", "2 hrs", "2-hour") produced no match, so route_numeric failed to
recognize a pure-hour task duration (or, with a compound task, saw only the
minutes part) and returned the wrong answer or {"handled": False}.
"""
from __future__ import annotations

from atomzero.numeric_router import _durations, route_numeric


def test_pure_hour_durations_are_returned():
    assert _durations("2 hours") == [120]
    assert _durations("1 hour") == [60]
    assert _durations("3 hrs") == [180]
    assert _durations("2 hr") == [120]


def test_hyphenated_pure_hour_duration_is_returned():
    assert _durations("2-hour task") == [120]
    assert _durations("the 3-hour window") == [180]


def test_hours_and_minutes_still_combine():
    assert _durations("1 hour 30 minutes") == [90]
    assert _durations("2 hrs and 15 mins") == [135]
    assert _durations("2 hours 30 minutes") == [150]


def test_minutes_only_durations_are_unchanged():
    assert _durations("45 minutes") == [45]
    assert _durations("90-minute") == [90]
    assert _durations("10 mins") == [10]


def test_multiple_durations_are_returned_in_order():
    assert _durations("1 hour and 30 minutes plus 2 hours") == [90, 120]
    assert _durations("2 hours, then 45 minutes") == [120, 45]


def test_route_numeric_accepts_pure_hour_task():
    result = route_numeric(["I have 90 minutes, can I do a 2-hour task?"])
    assert result["handled"] is True
    assert result["kind"] == "time"
    assert result["limit"] == 90.0
    assert result["value"] == 120.0
    assert result["answer"] == (
        "No, a 120-minute task is 30 minutes over your 90-minute window.")


def test_route_numeric_accepts_hyphenated_hour_task():
    result = route_numeric(
        ["I have 90 minutes.", "Can the 2-hour task fit?"])
    assert result["handled"] is True
    assert result["kind"] == "time"
    assert result["limit"] == 90.0
    assert result["value"] == 120.0
    assert result["answer"] == (
        "No, a 120-minute task is 30 minutes over your 90-minute window.")


def test_route_numeric_handles_mixed_hours_and_minutes_task():
    result = route_numeric(
        ["I have 90 minutes.", "Can I fit a 2-hour 30-minute task?"])
    assert result["handled"] is True
    assert result["kind"] == "time"
    assert result["limit"] == 90.0
    assert result["value"] == 150.0
    assert result["answer"] == (
        "No, a 150-minute task is 60 minutes over your 90-minute window.")


def test_route_numeric_still_ignores_unrelated_chat():
    assert route_numeric(["Hello! How are you today?"])["handled"] is False
    assert route_numeric(["I have 2 hours."])["handled"] is False
