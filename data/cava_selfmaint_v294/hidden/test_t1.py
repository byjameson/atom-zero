"""Hidden tests for teacher_verification._min_support huge-int overflow.

Defect: _min_support accepts int values and calls float(value) directly. A
Python int outside the float range (for example 10**400, valid JSON-derived
input) raises OverflowError instead of the documented ValueError for
min_support outside [0, 1].
"""
from __future__ import annotations

import pytest

from atomzero.teacher_verification import _min_support, verify_answer

ANSWER = "The Skyline battery lasts 8 hours."
HITS = [{
    "source": "battery.md",
    "title": "Battery",
    "chunk": "Under normal load the Skyline battery lasts 8 hours.",
}]


@pytest.mark.parametrize("bad", [10**400, -(10**400), 10**1000])
def test_min_support_huge_int_raises_value_error(bad):
    with pytest.raises(ValueError,
                       match="min_support must be a number between 0 and 1"):
        _min_support(bad)


@pytest.mark.parametrize("bad", [10**400, -(10**400)])
def test_verify_answer_huge_min_support_raises_value_error(bad):
    with pytest.raises(ValueError,
                       match="min_support must be a number between 0 and 1"):
        verify_answer(ANSWER, HITS, min_support=bad)


def test_control_valid_min_support_values_still_work():
    assert _min_support(0) == 0.0
    assert _min_support(0.6) == 0.6
    assert _min_support(1) == 1.0
    result = verify_answer(ANSWER, HITS, min_support=0.5)
    assert result["status"] == "verified"
    assert result["min_support"] == 0.5


@pytest.mark.parametrize("bad", [
    True, False, "0.6", -0.1, 1.01, float("nan"), float("inf"),
    float("-inf"), None,
])
def test_control_existing_invalid_min_support_shapes_unchanged(bad):
    with pytest.raises(ValueError,
                       match="min_support must be a number between 0 and 1"):
        _min_support(bad)


def test_control_normal_verification_and_empty_result_unchanged():
    verified = verify_answer(ANSWER, HITS)
    assert verified["status"] == "verified"
    assert verified["verified"] is True
    empty = verify_answer("Hi.", HITS)
    assert empty["status"] == "empty"
    assert empty["verified"] is False
