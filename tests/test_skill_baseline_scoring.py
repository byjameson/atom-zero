"""Tests for strict v23 skill scoring."""
from __future__ import annotations

from research.eval_skill_baseline import score


def test_integer_score_is_strict_but_allows_a_period():
    row = {"check": {"kind": "integer", "value": 158}}
    assert score(row, "158")
    assert score(row, " 158. ")
    assert not score(row, "158 jars")
    assert not score(row, "157")


def test_date_score_is_strict_iso():
    row = {"check": {"kind": "iso_date", "value": "2027-06-20"}}
    assert score(row, "2027-06-20")
    assert score(row, '"2027-06-20"')
    assert not score(row, "June 20, 2027")
    assert not score(row, "2027-06-21")


def test_unknown_kind_fails():
    assert not score({"check": {"kind": "other", "value": "x"}}, "x")


def test_trace_final_extraction_and_scoring():
    from research.eval_skill_trace import extract_final, score as trace_score
    row = {"check": {"kind": "integer", "value": 104}}
    out = "14 x 5 = 70; 70 + 34 = 104. Answer: 104"
    assert extract_final(out) == "104"
    assert trace_score(row, out)
    assert trace_score(row, "Answer: 104.")
    date_row = {"check": {"kind": "iso_date", "value": "2029-10-24"}}
    date_out = "Start 2029-10-18; add 6 days = 2029-10-24. Answer: 2029-10-24"
    assert extract_final(date_out) == "2029-10-24"
    assert trace_score(date_row, date_out)
    assert not trace_score(row, "Answer: 105")
