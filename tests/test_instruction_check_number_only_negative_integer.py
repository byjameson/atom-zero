"""Hidden tests for instruction_check.check_reply negative number_only values.

Defect: the number_only checker requires the reply to match ``\\d+``, so a
negative expected integer can never pass. The prompt parser and repair helper
can produce negative values (for example "Subtract 7 from 3" -> -4 and
str(-4) -> "-4"), so check_reply must accept a leading minus sign and compare
the integer value.
"""
from __future__ import annotations

import pytest

from atomzero.instruction_check import check_reply
from atomzero.instruction_repair import repair_candidates
from atomzero.instruction_verifier import parse_check, select_answer


def _row(value):
    return {"type": "number_only", "check": {"value": value}}


def test_negative_number_only_matches_expected_value():
    assert check_reply(_row(-4), "-4") == (True, "got=-4")


def test_negative_number_only_mismatch_is_rejected():
    assert check_reply(_row(-4), "-3") == (False, "got=-3")


def test_negative_prompt_parses_to_negative_expected_value():
    assert parse_check(
        "Subtract 7 from 3. Return nothing but the integer.") == (
            "number_only", {"value": -4})


def test_select_answer_chooses_the_negative_candidate():
    prompt = "Subtract 7 from 3. Return nothing but the integer."
    chosen, kind, check, passed = select_answer(prompt, ["4", "-4"])
    assert kind == "number_only"
    assert check == {"value": -4}
    assert passed == [False, True]
    assert chosen == 1


def test_repair_candidate_for_negative_arithmetic_passes_checker():
    prompt = "Subtract 7 from 3. Return nothing but the integer."
    parsed = parse_check(prompt)
    repaired = repair_candidates(prompt, parsed, ["4"])
    assert "-4" in repaired
    assert check_reply(_row(-4), "-4")[0] is True


def test_control_positive_number_only_still_passes():
    assert check_reply(_row(42), "42") == (True, "got=42")


def test_control_positive_mismatch_is_still_rejected():
    assert check_reply(_row(42), "41") == (False, "got=41")


@pytest.mark.parametrize("reply", [
    "", "abc", "minus four", "-4.0", "4 4", "--4", "4, -4",
])
def test_control_non_integer_replies_are_still_rejected(reply):
    ok, note = check_reply(_row(-4), reply)
    assert ok is False


def test_control_whitespace_around_negative_integer_is_trimmed():
    assert check_reply(_row(-4), "  -4  ") == (True, "got=-4")
