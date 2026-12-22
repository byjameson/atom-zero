"""Hidden tests for format_router._arith operand-boundary matching.

Defect: _EXPR has no operand boundaries, so _arith matches a suffix of a
longer integer (for example the last nine digits of 12345678901) or the
fractional tail of a decimal (1.5 plus 2 -> 5 plus 2), and route_format
returns a wrong number instead of leaving the reply unchanged.
"""
from __future__ import annotations

import pytest

from atomzero.format_router import route_format

UNCHANGED = "model reply unchanged."


@pytest.mark.parametrize("prompt", [
    "What is 12345678901 plus 1? Number only.",
    "What is 10000000000 times 2? Number only.",
    "What is 1234567890123 minus 4? Number only.",
    "What is 98765432109 divided by 3? Number only.",
])
def test_long_integer_operand_is_not_partially_matched(prompt):
    assert route_format(prompt, UNCHANGED) == UNCHANGED


@pytest.mark.parametrize("prompt", [
    "What is 1.5 plus 2? Number only.",
    "What is 2.25 times 3? Number only.",
])
def test_decimal_left_operand_is_not_partially_matched(prompt):
    assert route_format(prompt, UNCHANGED) == UNCHANGED


def test_decimal_right_operand_is_not_partially_matched():
    assert route_format(
        "What is 2 plus 3.5? Number only.", UNCHANGED) == UNCHANGED


def test_control_valid_integer_arithmetic_still_works():
    assert route_format(
        "What is 17 times 3? Reply with the number only.", "18") == "51"
    assert route_format("Compute 13 x 6. Answer with just the number.",
                        "13 x 6 is 78") == "78"
    assert route_format("What is 12 divided by 4? Number only.", "3") == "3"
    assert route_format("What is 999999999 plus 1? Number only.",
                        "x") == "1000000000"


def test_control_negative_operand_and_sentence_period_still_work():
    assert route_format("What is -5 plus 3? Number only.",
                        "the answer is -2") == "-2"
    assert route_format("Compute 13 x 6. Answer with just the number.",
                        "13 x 6 is 78") == "78"


def test_control_year_range_and_ambiguous_expression_unchanged():
    assert route_format(
        "In 2020-2021, what is 10 times 2? Number only.", "20") == "20"
    assert route_format(
        "What is 2 + 2 * 3? Number only.", "8") == "8"


def test_control_number_only_still_answers_empty_reply():
    assert route_format("What is 7 times 8? Number only.", "") == "56"
    assert route_format("What is 0 plus 0? Number only.", "") == "0"
