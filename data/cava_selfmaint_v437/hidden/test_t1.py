"""Hidden audit69 tests: parse_benchmark_summary deep JSON recursion.

Target: atomzero/scoreboard.py::parse_benchmark_summary(). It catches only
json.JSONDecodeError around json.loads; deeply nested JSON raises
RecursionError and escapes instead of treating the input as non-JSON and
falling back to the summary regex / ValueError. Deep documents must raise
ValueError or use the text summary; valid/malformed summaries stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import pytest

from atomzero.scoreboard import parse_benchmark_summary


def _deep_array(depth: int = 2000) -> str:
    return "[" * depth + "]" * depth


def _deep_object(depth: int = 2000) -> str:
    return '{"x":' * depth + "1" + "}" * depth


# ---------------------------------------------------------------- defects

def test_defect_deep_array_raises_value_error():
    with pytest.raises(ValueError, match="no benchmark totals found"):
        parse_benchmark_summary(_deep_array())


def test_defect_deep_object_raises_value_error():
    with pytest.raises(ValueError, match="no benchmark totals found"):
        parse_benchmark_summary(_deep_object())


def test_defect_deep_array_falls_back_to_summary_regex():
    text = _deep_array() + "\nsummary: 3/4 checks passed"
    assert parse_benchmark_summary(text) == {
        "benchmark_passed": 3, "benchmark_total": 4}


def test_defect_deep_object_falls_back_to_summary_regex():
    text = _deep_object(1500) + "\nsummary: 9/12 checks passed"
    assert parse_benchmark_summary(text) == {
        "benchmark_passed": 9, "benchmark_total": 12}


def test_defect_shallow_object_with_deep_extra_value_does_not_raise_recursion():
    nested = _deep_array(1500)
    text = '{"passed": 3, "total": 4, "extra": ' + nested + "}"
    with pytest.raises(ValueError, match="no benchmark totals found"):
        parse_benchmark_summary(text)


# ---------------------------------------------------------------- controls

def test_control_malformed_json_without_summary_raises_value_error():
    with pytest.raises(ValueError, match="no benchmark totals found"):
        parse_benchmark_summary("{not json")


def test_control_malformed_json_with_summary_uses_regex():
    text = "{broken\nsummary: 4/5 checks passed"
    assert parse_benchmark_summary(text) == {
        "benchmark_passed": 4, "benchmark_total": 5}


def test_control_valid_json_counts_unchanged():
    assert parse_benchmark_summary('{"passed": 7, "total": 9}') == {
        "benchmark_passed": 7, "benchmark_total": 9}


def test_control_valid_json_passed_over_total_still_rejected():
    with pytest.raises(ValueError):
        parse_benchmark_summary('{"passed": 6, "total": 5}')


def test_control_valid_json_bool_counts_still_rejected():
    with pytest.raises(ValueError):
        parse_benchmark_summary('{"passed": true, "total": 2}')


def test_control_last_text_summary_match_wins():
    text = "summary: 1/9 checks passed\nsummary: 8/9 checks passed"
    assert parse_benchmark_summary(text) == {
        "benchmark_passed": 8, "benchmark_total": 9}


def test_control_non_string_input_unchanged():
    with pytest.raises(ValueError, match="benchmark output must be text"):
        parse_benchmark_summary(123)
