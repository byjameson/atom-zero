"""Hidden audit73 tests: instruction_verifier._number oversized digit tokens.

Target: atomzero/instruction_verifier.py::_number(). `token.isdigit()` accepts
arbitrarily long digit strings and non-ASCII digit-like characters such as
superscript two, then unguarded int(token) raises ValueError (Python 4300-digit
limit or invalid literal) and escapes parse_check / select_answer / _first_count
instead of treating the token as unrecognized. Unconvertible digit tokens must
return None; ordinary digits, number words, Unicode decimal digits, normal
count parsing, exact/max/min limits and select_answer controls stay unchanged.
CPU-only deterministic.
"""
from __future__ import annotations

from atomzero.instruction_verifier import (_first_count, _number, parse_check,
                                           select_answer)

HUGE = "9" * 5000


# ---------------------------------------------------------------- defects

def test_defect_huge_digit_token_returns_none():
    assert _number(HUGE) is None


def test_defect_superscript_and_mixed_digitlike_tokens_return_none():
    assert _number("\u00b2") is None
    assert _number("\u00b2\u00b3") is None


def test_defect_first_count_skips_huge_token():
    assert _first_count("word " + HUGE + " items") is None
    assert _first_count("word \u00b2 items") is None


def test_defect_parse_check_exact_words_huge_count_returns_none():
    assert parse_check("Return exactly " + HUGE + " words: 'x'") is None


def test_defect_parse_check_sentence_count_huge_returns_none():
    assert parse_check("Write exactly " + HUGE + " sentences about cats.") is None


def test_defect_parse_check_min_items_huge_returns_none():
    assert parse_check("Give at least " + HUGE + " items for the trip.") is None


def test_defect_select_answer_huge_count_is_unparsed():
    assert select_answer(
        "Return exactly " + HUGE + " words: 'x'", ["a", "b"]) == (
            None, None, None, [False, False])


# ---------------------------------------------------------------- controls

def test_control_number_basic_and_unicode_decimal_digits_unchanged():
    assert _number(" 42 ") == 42
    assert _number("0") == 0
    assert _number("three") == 3
    assert _number("Three") == 3
    assert _number("\u0663") == 3  # Arabic-Indic digit 3 still parses
    assert _number("") is None
    assert _number(None) is None
    assert _number("abc") is None
    assert _number("3.5") is None
    assert _number("-3") is None


def test_control_large_valid_digit_token_under_limit_unchanged():
    token = "9" * 100
    assert _number(token) == int(token)


def test_control_first_count_normal_values_unchanged():
    assert _first_count("use three items") == 3
    assert _first_count("x 9 items") == 9
    assert _first_count("only one item") is None
    assert _first_count("one two three") == 2


def test_control_parse_check_normal_counts_unchanged():
    assert parse_check("Return exactly 3 words: 'warm bread'") == (
        "exact_words", {"count": 3})
    assert parse_check("Write two sentences about the sea.") == (
        "sentence_count", {"count": 2})
    assert parse_check("List exactly 4 bullet points about the sea.") == (
        "bullet_count", {"count": 4})
    assert parse_check("Give at least 3 items for the trip.") == (
        "min_items", {"min_items": 3})


def test_control_select_answer_normal_exact_words_unchanged():
    chosen, kind, check, passed = select_answer(
        "Return exactly 2 words: 'warm bread'", ["warm bread", "cold"])
    assert chosen == 0
    assert kind == "exact_words"
    assert check == {"count": 2}
    assert passed == [True, False]
