"""Hidden audit80 tests: instruction_verifier._parse_number_only huge digits.

Target: atomzero/instruction_verifier.py::_parse_number_only. Raw digit regex
groups passed to int() hit Python's 4300-digit conversion limit on huge
arithmetic operands and raise ValueError out of parse_check/select_answer
instead of treating the prompt as unparsed. Huge operands must return None
without leaking ValueError/OverflowError; normal arithmetic is unchanged.
"""
from __future__ import annotations

import pytest

from atomzero.instruction_verifier import (
    _parse_number_only, parse_check, select_answer)

HUGE = "9" * 5000


def _prompt(expr: str) -> str:
    return f"What is {expr}? Answer with the number only, digits only."


# ---------------------------------------------------------------- defects

def test_defect_huge_sum_returns_none():
    prompt = _prompt(HUGE + " + 1")
    assert _parse_number_only(prompt.lower()) is None
    assert parse_check(prompt) is None


def test_defect_huge_product_returns_none():
    assert parse_check(_prompt(HUGE + " x 2")) is None


def test_defect_huge_times_returns_none():
    assert parse_check(_prompt(HUGE + " times 2")) is None


def test_defect_huge_add_words_returns_none():
    assert parse_check(_prompt("add " + HUGE + " and 1")) is None


def test_defect_huge_operand_never_leaks_value_error():
    for expr in (HUGE + " + 1", "1 + " + HUGE, HUGE + " x 2",
                 "sum of " + HUGE + " and 1"):
        prompt = _prompt(expr)
        try:
            out = parse_check(prompt)
        except (ValueError, OverflowError):
            pytest.fail(f"leaked conversion error for {expr[:20]!r}")
        assert out is None


def test_defect_select_answer_huge_operand_unparsed():
    assert select_answer(_prompt(HUGE + " + 1"), ["0", "1"]) == (
        None, None, None, [False, False])


# ---------------------------------------------------------------- controls

def test_control_normal_sum_unchanged():
    prompt = _prompt("2 + 3")
    assert _parse_number_only(prompt.lower()) == {"value": 5}
    assert parse_check(prompt) == ("number_only", {"value": 5})


def test_control_normal_product_unchanged():
    assert parse_check(_prompt("6 x 7")) == ("number_only", {"value": 42})
    assert parse_check(_prompt("6 times 7")) == ("number_only", {"value": 42})


def test_control_large_operand_under_limit_unchanged():
    value = "9" * 100
    expected = int(value) + 1
    assert parse_check(_prompt(value + " + 1")) == (
        "number_only", {"value": expected})


def test_control_select_answer_normal_unchanged():
    result = select_answer(_prompt("2 + 3"), ["4", "5"])
    assert result[0] == 1
    assert result[1] == "number_only"
    assert result[2] == {"value": 5}
    assert result[3] == [False, True]


def test_control_no_number_only_cue_unchanged():
    assert parse_check("What is 2 + 3?") is None
    assert select_answer("What is 2 + 3?", ["5"]) == (
        None, None, None, [False])
