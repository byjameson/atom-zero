"""Hidden tests for format_router._arith multiple-expression handling.

Defect: _arith takes the first arithmetic expression it finds and returns its
value even when the prompt contains several expressions. The module contract
says a single ``a op b`` arithmetic prompt is computed exactly; an ambiguous
prompt with multiple expressions must leave the model reply unchanged instead
of silently answering only the first expression.
"""
from __future__ import annotations

import pytest

from atomzero.format_router import route_format

UNCHANGED = "model reply unchanged."


def test_two_addition_expressions_leave_reply_unchanged():
    assert route_format(
        "What is 1 plus 2 and 3 plus 4? Number only.",
        UNCHANGED) == UNCHANGED


@pytest.mark.parametrize("prompt", [
    "Compute 2 plus 3 and 10 times 4. Number only.",
    "What is 9 minus 4 and 6 divided by 2? Reply with just the number.",
    "Calculate 7 x 8 and 12 + 5. Answer with just the number.",
])
def test_two_expressions_with_mixed_operations_are_unchanged(prompt):
    assert route_format(prompt, UNCHANGED) == UNCHANGED


def test_three_expressions_leave_reply_unchanged():
    assert route_format(
        "What is 1 + 2, 3 + 4 and 5 + 6? Number only.",
        UNCHANGED) == UNCHANGED


def test_multiple_expressions_with_empty_reply_stay_empty():
    assert route_format(
        "What is 1 plus 2 and 3 plus 4? Number only.", "") == ""


def test_control_single_expression_still_computes():
    assert route_format(
        "What is 17 times 3? Reply with the number only.", "18") == "51"
    assert route_format(
        "Compute 13 x 6. Answer with just the number.", "13 x 6 is 78") == "78"
    assert route_format(
        "What is 12 divided by 4? Number only.", "3") == "3"


def test_control_single_expression_with_year_range_still_computes():
    assert route_format(
        "In 2020-2021, what is 10 times 2? Number only.", "20") == "20"


def test_control_longer_expression_is_still_left_unchanged():
    assert route_format("What is 2 + 2 * 3? Number only.", "8") == "8"


def test_control_negative_single_expression_still_computes():
    assert route_format(
        "What is -5 plus 3? Number only.", "the answer is -2") == "-2"
