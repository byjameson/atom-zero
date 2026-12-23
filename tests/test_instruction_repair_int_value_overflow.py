"""Hidden audit68 tests: instruction_repair._int_value overflow.

Target: atomzero/instruction_repair.py::_int_value(). It converts parsed
check counts with int(value) inside except (TypeError, ValueError); non-finite
values such as float("inf") or JSON 1e400 raise OverflowError, escaping
repair_candidates() instead of treating the check as absent like other invalid
values. Overflowing values must yield None / leave candidates unchanged;
valid integer, numeric-string, float and bool handling stays unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

from decimal import Decimal

from atomzero.instruction_repair import _int_value, repair_candidates


# ---------------------------------------------------------------- defects

def test_defect_int_value_positive_infinity_returns_none():
    assert _int_value({"count": float("inf")}, "count") is None


def test_defect_int_value_negative_infinity_returns_none():
    assert _int_value({"count": float("-inf")}, "count") is None


def test_defect_int_value_large_json_float_returns_none():
    assert _int_value({"count": 1e400}, "count") is None


def test_defect_int_value_decimal_infinity_returns_none():
    assert _int_value({"count": Decimal("Infinity")}, "count") is None


def test_defect_repair_sentence_count_infinity_does_not_raise():
    assert repair_candidates(
        "Use exactly 2 sentences.", ("sentence_count", {"count": float("inf")}),
        ["One. Two. Three."]) == ["One. Two. Three."]


def test_defect_repair_max_words_negative_infinity_does_not_raise():
    assert repair_candidates(
        "Use at most 3 words.", ("max_words", {"max_words": float("-inf")}),
        ["one two three four"]) == ["one two three four"]


def test_defect_repair_bullet_count_infinity_does_not_raise():
    text = "- one\n- two\n- three"
    assert repair_candidates(
        "Use at most 2 bullets.", ("bullet_count", {"count": float("inf")}),
        [text]) == [text]


def test_defect_repair_exact_words_infinity_count_does_not_raise():
    assert repair_candidates(
        'Use exactly 2 words such as "red green".',
        ("exact_words", {"count": float("inf")}),
        ["red green"]) == ["red green"]


# ---------------------------------------------------------------- controls

def test_control_valid_integer_and_string_counts_unchanged():
    assert _int_value({"count": 3}, "count") == 3
    assert _int_value({"count": "4"}, "count") == 4


def test_control_float_truncation_and_bool_unchanged():
    assert _int_value({"count": 3.9}, "count") == 3
    assert _int_value({"count": True}, "count") is None
    assert _int_value({}, "count") is None


def test_control_non_numeric_and_nan_still_return_none():
    assert _int_value({"count": "abc"}, "count") is None
    assert _int_value({"count": float("nan")}, "count") is None
    assert _int_value({"count": None}, "count") is None


def test_control_valid_repairs_still_work():
    assert repair_candidates(
        "Use exactly 2 sentences.", ("sentence_count", {"count": 2}),
        ["One. Two. Three."]) == ["One. Two. Three.", "One. Two."]
    assert repair_candidates(
        "Use at most 2 words.", ("max_words", {"max_words": 2}),
        ["one two three"]) == ["one two three", "one two"]
