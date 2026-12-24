"""Hidden audit76 tests: numeric_router._money >4300-digit amount limit.

Target: atomzero/numeric_router.py::_money(). _amount returns Decimal, and
for integral values `_money` does f"${int(value)}": a >4300-digit integer hits
Python's int-to-string conversion limit and raises ValueError, crashing
route_numeric on huge dollar amounts instead of formatting deterministically.
Huge integral Decimal amounts must format directly; normal int/float/Decimal
formatting, budget/time routes, 400-digit amounts and unhandled inputs stay
unchanged. CPU-only deterministic.
"""
from __future__ import annotations

from decimal import Decimal

import pytest

from atomzero.numeric_router import _amount, _money, route_numeric

HUGE = "9" * 5000
HUGE400 = "9" * 400


# ---------------------------------------------------------------- defects

def test_defect_money_huge_integral_decimal():
    assert _money(_amount(HUGE)) == "$" + HUGE


def test_defect_money_huge_integral_with_zero_cents():
    assert _money(_amount(HUGE + ".00")) == "$" + HUGE


def test_defect_route_budget_huge_limit():
    result = route_numeric([
        "My budget is $" + HUGE + ".",
        "Can I spend $300?",
    ])
    assert result["handled"] is True
    assert result["kind"] == "budget"
    assert result["answer"] == (
        f"Yes, $300 is within your ${HUGE} budget.")


def test_defect_route_budget_huge_spend_over_normal():
    result = route_numeric([
        "My budget is $500.",
        "Can I spend $" + HUGE + "?",
    ])
    assert result["handled"] is True
    assert result["kind"] == "budget"
    assert result["answer"].startswith(
        f"No, ${HUGE} is over your $500 budget by $")
    assert result["answer"].endswith(".")


def test_defect_route_equal_huge_amounts():
    result = route_numeric([
        "My budget is $" + HUGE + ", can I spend $" + HUGE + "?",
    ])
    assert result["handled"] is True
    assert result["answer"] == (
        f"Yes, ${HUGE} is exactly your ${HUGE} budget.")


def test_defect_route_single_turn_huge_limit():
    result = route_numeric([
        "My budget is $" + HUGE + ", can I spend $300?",
    ])
    assert result["handled"] is True
    assert result["answer"] == (
        f"Yes, $300 is within your ${HUGE} budget.")


# ---------------------------------------------------------------- controls

def test_control_normal_money_formatting_unchanged():
    assert _money(_amount("300")) == "$300"
    assert _money(_amount("1,250.50")) == "$1250.50"
    assert _money(_amount("0.5")) == "$0.50"
    assert _money(_amount("0")) == "$0"
    assert _money(1250.0) == "$1250"
    assert _money(1250.5) == "$1250.50"
    assert _money(0) == "$0"
    assert _money(Decimal("1250.00")) == "$1250"
    assert _money(Decimal("1250.25")) == "$1250.25"


def test_control_normal_budget_and_time_routes_unchanged():
    result = route_numeric([
        "I can spend up to $1,250.50.",
        "Is $900.25 okay?",
    ])
    assert result["answer"] == (
        "Yes, $900.25 is within your $1250.50 budget.")
    over = route_numeric(["My budget is $500.", "Can I spend $650?"])
    assert over["answer"] == (
        "No, $650 is over your $500 budget by $150.")
    timed = route_numeric([
        "I have 45 minutes.",
        "Can I do a 30-minute task?",
    ])
    assert timed["kind"] == "time"
    assert timed["answer"] == (
        "Yes, 30 minutes fits in your 45-minute window.")


def test_control_400_digit_amounts_still_work():
    assert _money(_amount(HUGE400)) == "$" + HUGE400
    result = route_numeric([
        "My budget is $" + HUGE400 + ".",
        "Can I spend $300?",
    ])
    assert result["handled"] is True
    assert result["answer"] == (
        f"Yes, $300 is within your ${HUGE400} budget.")


def test_control_invalid_amount_and_unhandled_inputs_unchanged():
    with pytest.raises(ValueError):
        _amount("not-a-number")
    assert route_numeric(["Hello! How are you today?"]) == {
        "handled": False}
    assert route_numeric(
        ["My budget is $2k. Can I spend $1500?"])["handled"] is False
