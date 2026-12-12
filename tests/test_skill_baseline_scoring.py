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
