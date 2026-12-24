"""Hidden audit72 tests: scoreboard._pytest_counts oversized digit token.

Target: atomzero/scoreboard.py::_pytest_counts(). int(number) has no guard; a
pytest summary line with an oversized digit run (>4300 digits) raises raw
ValueError from Python's int-conversion limit, escaping parse_pytest_summary
instead of returning None / ValueError('no pytest totals found in output') or
falling back to an earlier valid summary line. Malformed tokens must be skipped
without crashing; valid summaries/counts stay unchanged. CPU-only.
"""
from __future__ import annotations

from atomzero.scoreboard import _pytest_counts, parse_pytest_summary


def _huge(digits=5000):
    return "9" * digits


# ---------------------------------------------------------------- defects

def test_defect_huge_digit_token_returns_none():
    assert _pytest_counts(_huge() + " passed in 0.1s") is None


def test_defect_parse_pytest_summary_huge_digits_raises_documented_error():
    try:
        parse_pytest_summary(_huge() + " passed in 0.1s")
    except ValueError as exc:
        assert "no pytest totals found in output" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_defect_valid_earlier_line_survives_huge_digit_line():
    text = "857 passed in 81.49s\n" + _huge() + " passed in 0.1s\n"
    assert parse_pytest_summary(text) == {
        "tests_passed": 857, "tests_failed": 0}


def test_defect_huge_skipped_and_warning_tokens_skipped():
    assert _pytest_counts(_huge() + " skipped in 0.1s") is None
    assert _pytest_counts(_huge() + " warnings in 0.1s") is None


def test_defect_huge_digits_with_commas_skipped():
    line = "9," * 5000 + "9 passed in 0.1s"
    assert _pytest_counts(line) is None


# ---------------------------------------------------------------- controls

def test_control_standard_summaries_unchanged():
    assert parse_pytest_summary("857 passed in 81.49s") == {
        "tests_passed": 857, "tests_failed": 0}
    assert parse_pytest_summary("2 failed, 855 passed in 12.3s") == {
        "tests_passed": 855, "tests_failed": 2}
    assert parse_pytest_summary(
        "1 passed, 2 skipped, 1 warning in 0.5s") == {
        "tests_passed": 1, "tests_failed": 0}
    assert parse_pytest_summary("1 passed, 2 errors in 0.4s") == {
        "tests_passed": 1, "tests_failed": 2}


def test_control_thousands_separators_unchanged():
    assert parse_pytest_summary("1,234 passed in 5.0s") == {
        "tests_passed": 1234, "tests_failed": 0}


def test_control_last_valid_summary_line_wins():
    text = "1 passed in 0.1s\ntrailing noise\n2 failed, 3 passed in 1.0s\n"
    assert parse_pytest_summary(text) == {
        "tests_passed": 3, "tests_failed": 2}


def test_control_empty_and_no_tests_raise_documented_error():
    for text in ("", "no tests ran in 0.01s"):
        try:
            parse_pytest_summary(text)
        except ValueError as exc:
            assert "no pytest totals found in output" in str(exc)
        else:
            raise AssertionError("expected ValueError")


def test_control_non_string_and_line_without_time():
    try:
        parse_pytest_summary(123)
    except ValueError as exc:
        assert "pytest output must be text" in str(exc)
    else:
        raise AssertionError("expected ValueError")
    assert _pytest_counts("5 passed") is None
    assert _pytest_counts("5 passed in 0.1s") == {
        "tests_passed": 5, "tests_failed": 0}
