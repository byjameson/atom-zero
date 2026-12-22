"""Hidden tests for numeric_router huge dollar amount overflow.

Defect: _amount converts arbitrary-length amount strings with float(), so a
finite 400-digit dollar amount becomes inf. _money then calls int(inf) and
raises OverflowError instead of returning a deterministic budget answer.
"""
from __future__ import annotations

import pytest

from atomzero.numeric_router import _amount, _money, route_numeric


HUGE = "9" * 400


def test_large_limit_multiturn_is_handled_exactly():
    result = route_numeric([
        "My budget is $" + HUGE + ".",
        "Can I spend $300?",
    ])
    assert result["handled"] is True
    assert result["kind"] == "budget"
    assert result["answer"] == (
        f"Yes, $300 is within your ${HUGE} budget.")


def test_large_spend_over_normal_limit_is_handled():
    result = route_numeric([
        "My budget is $500.",
        "Can I spend $" + HUGE + "?",
    ])
    assert result["handled"] is True
    assert result["kind"] == "budget"
    assert result["answer"].startswith(
        f"No, ${HUGE} is over your $500 budget by $")
    assert result["answer"].endswith(".")


def test_large_limit_single_turn_is_handled_exactly():
    result = route_numeric([
        "My budget is $" + HUGE + ", can I spend $300?",
    ])
    assert result["handled"] is True
    assert result["answer"] == (
        f"Yes, $300 is within your ${HUGE} budget.")


def test_large_equal_amounts_report_exact_budget():
    result = route_numeric([
        "My budget is $" + HUGE + ", can I spend $" + HUGE + "?",
    ])
    assert result["handled"] is True
    assert result["answer"] == (
        f"Yes, ${HUGE} is exactly your ${HUGE} budget.")


def test_large_decimal_amounts_keep_two_decimal_formatting():
    limit = HUGE + ".99"
    spend = HUGE + ".50"
    result = route_numeric([
        "My budget is $" + limit + ".",
        "Can I spend $" + spend + "?",
    ])
    assert result["handled"] is True
    assert result["answer"] == (
        f"Yes, ${spend} is within your ${limit} budget.")


def test_control_normal_budget_answers_unchanged():
    result = route_numeric([
        "I can spend up to $1,250.50.",
        "Is $900.25 okay?",
    ])
    assert result["answer"] == (
        "Yes, $900.25 is within your $1250.50 budget.")
    over = route_numeric(["My budget is $500.", "Can I spend $650?"])
    assert over["answer"] == (
        "No, $650 is over your $500 budget by $150.")


def test_control_time_route_and_plain_chat_unchanged():
    timed = route_numeric([
        "I have 45 minutes.",
        "Can I do a 30-minute task?",
    ])
    assert timed["kind"] == "time"
    assert timed["answer"] == (
        "Yes, 30 minutes fits in your 45-minute window.")
    assert route_numeric(["Hello! How are you today?"]) == {
        "handled": False}
    assert route_numeric(
        ["My budget is $2k. Can I spend $1500?"])["handled"] is False


def test_control_small_amount_roundtrip_and_invalid_value():
    assert _money(_amount("300")) == "$300"
    assert _money(_amount("1,250.50")) == "$1250.50"
    assert _money(_amount("0.5")) == "$0.50"
    with pytest.raises(ValueError):
        _amount("not-a-number")
