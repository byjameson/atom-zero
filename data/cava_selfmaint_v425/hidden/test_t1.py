"""Hidden audit66 tests: answerability._numbers splits multi-separator numbers.

Target: atomzero/answerability.py::_numbers(). NUMBER_RE accepts only one
separator group, so $1,250.50 and 1,234,567 are split into fragments,
inflating novel_number/answer_candidate_count features. Multi-group separated
numbers must be one token; decimals/single-comma/code-year controls stay
unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

from atomzero.answerability import _numbers, extract_features


# ---------------------------------------------------------------- defects

def test_defect_thousands_and_decimal_is_one_number():
    assert _numbers("$1,250.50") == {"1,250.50"}


def test_defect_two_thousands_groups_is_one_number():
    assert _numbers("1,234,567") == {"1,234,567"}


def test_defect_three_thousands_groups_with_decimal():
    assert _numbers("Total 1,234,567.89 units") == {"1,234,567.89"}


def test_defect_multiple_separator_numbers_in_sentence():
    assert _numbers("from 1,000.25 to 2,500,000") == {
        "1,000.25", "2,500,000"}


def test_defect_extract_features_multi_group_number_is_single_novel():
    features = extract_features(
        "What is the total?",
        [{"chunk": "The total is 1,234,567.", "rerank_score": 0.9}])
    assert features["novel_number"] == 1.0
    assert features["answer_candidate_count"] == 1.0


def test_defect_extract_features_decimal_thousands_single_novel():
    features = extract_features(
        "How much is it?",
        [{"chunk": "It costs $1,250.50 today.", "rerank_score": 0.9}])
    assert features["novel_number"] == 1.0


# ---------------------------------------------------------------- controls

def test_control_simple_decimal_unchanged():
    assert _numbers("3.14") == {"3.14"}


def test_control_single_comma_unchanged():
    assert _numbers("1,000") == {"1,000"}


def test_control_percent_and_hyphen_code_unchanged():
    assert _numbers("12.5%") == {"12.5"}
    assert _numbers("L-7781") == {"7781"}


def test_control_year_and_single_separator_locale_unchanged():
    assert _numbers("in 1990") == {"1990"}
    assert _numbers("1,25") == {"1,25"}


def test_control_empty_and_none_unchanged():
    assert _numbers("") == set()
    assert _numbers(None) == set()


def test_control_no_separator_numbers_unchanged():
    assert _numbers("3 apples and 42 oranges") == {"3", "42"}
