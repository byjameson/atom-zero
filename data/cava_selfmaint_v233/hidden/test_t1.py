"""Hidden tests for context_budget.plan_hits positive integer bounds."""
from __future__ import annotations

import pytest

from atomzero.context_budget import plan_hits


def _v232_hit(chunk):
    return {"source": "s.txt", "chunk": chunk}


@pytest.mark.parametrize(("max_chars", "max_items"), [
    (0, 3), (-1, 3), (True, 3), (1.5, 3), ("5", 3),
    (10, 0), (10, -1), (10, True), (10, 1.5), (10, "2"),
])
def test_plan_hits_rejects_non_positive_or_non_integer_bounds(
        max_chars, max_items):
    with pytest.raises(ValueError):
        plan_hits([_v232_hit("hello")],
                  max_chars=max_chars, max_items=max_items)


def test_control_valid_bounds_selection_and_usage_unchanged():
    hits = [_v232_hit("x" * 100), _v232_hit("y" * 100),
            _v232_hit("z" * 100)]
    plan = plan_hits(hits, max_chars=250, max_items=2)
    assert [hit["chunk"] for hit in plan["hits"]] == ["x" * 100, "y" * 100]
    assert plan["used_chars"] == 200
    assert plan["used_tokens_estimate"] == 50
    assert plan["max_chars"] == 250 and plan["max_items"] == 2
    assert plan["dropped"] == [
        {"index": 2, "reason": "item_limit", "chars": 100}]


def test_control_first_hit_oversized_is_still_kept():
    hits = [_v232_hit("x" * 100), _v232_hit("y" * 100)]
    plan = plan_hits(hits, max_chars=10, max_items=3)
    assert len(plan["hits"]) == 1
    assert plan["used_chars"] == 100
    assert plan["within_budget"] is False
    assert plan["dropped"] == [
        {"index": 1, "reason": "char_budget", "chars": 100}]


def test_control_zero_cost_hits_and_empty_input_unchanged():
    plan = plan_hits([_v232_hit(""), _v232_hit(None)], max_chars=1,
                     max_items=2)
    assert len(plan["hits"]) == 2
    assert plan["used_chars"] == 0
    assert plan["within_budget"] is True
    empty = plan_hits([], max_chars=50, max_items=1)
    assert empty["hits"] == []
    assert empty["used_tokens_estimate"] == 0


def test_control_positive_one_bounds_still_work():
    plan = plan_hits([_v232_hit("abcd"), _v232_hit("efgh")],
                     max_chars=1, max_items=1)
    assert [hit["chunk"] for hit in plan["hits"]] == ["abcd"]
    assert plan["within_budget"] is False
    assert plan["dropped"][0]["reason"] == "item_limit"
