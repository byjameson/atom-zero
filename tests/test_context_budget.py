from atomzero.citation_gate import CitationGate
from atomzero.context_budget import (
    estimate_tokens, format_budget, plan_hits)
from atomzero.doc_memory import grounded_answer


def _hit(index, size):
    return {"source": f"s{index}", "chunk": "x" * size}


def test_plan_hits_keeps_first_hit_even_if_oversized():
    plan = plan_hits([_hit(1, 100), _hit(2, 100)], max_chars=10)
    assert len(plan["hits"]) == 1
    assert plan["used_chars"] == 100
    assert plan["within_budget"] is False
    assert plan["dropped"][0]["reason"] == "char_budget"


def test_plan_hits_respects_item_limit():
    plan = plan_hits([_hit(1, 10), _hit(2, 10), _hit(3, 10)],
                     max_chars=1000, max_items=2)
    assert len(plan["hits"]) == 2
    assert plan["dropped"][0]["reason"] == "item_limit"


def test_plan_hits_reports_usage_and_format():
    plan = plan_hits([_hit(1, 100), _hit(2, 100)],
                     max_chars=250, max_items=3)
    assert len(plan["hits"]) == 2
    assert plan["used_chars"] == 200
    assert plan["used_tokens_estimate"] == 50
    assert "context:" in format_budget(plan)
    assert estimate_tokens("abcd") == 1


def test_grounded_answer_exposes_context_budget():
    hit = {
        "source": "note.txt", "title": "Note", "section": "",
        "chunk": "The launch code is L-7781.", "rerank_score": 0.9,
        "kind": "document", "verified": True,
    }
    result = grounded_answer(
        "what is the launch code?", [hit],
        gate=CitationGate(mode="off"), max_context_chars=5)
    assert result["refused"] is False
    assert result["context_budget"]["used_chars"] == len(hit["chunk"])
    assert result["context_budget"]["within_budget"] is False


def test_a_none_chunk_costs_nothing():
    from atomzero.context_budget import plan_hits

    plan = plan_hits([{"chunk": None}], max_chars=3)
    assert plan["used_chars"] == 0
    assert plan["within_budget"] is True
    plan = plan_hits([{"chunk": None}, {"chunk": "abcd"}], max_chars=4)
    assert [hit.get("chunk") for hit in plan["hits"]] == [None, "abcd"]
    assert plan["dropped"] == []


def test_a_zero_cost_hit_is_not_dropped_for_the_budget():
    from atomzero.context_budget import plan_hits

    plan = plan_hits([{"chunk": "x" * 100}, {"chunk": ""}], max_chars=10)
    assert [hit.get("chunk") for hit in plan["hits"]] == ["x" * 100, ""]
    assert plan["dropped"] == []


def test_empty_text_has_no_token_estimate():
    from atomzero.context_budget import estimate_tokens, plan_hits

    assert estimate_tokens("") == 0
    assert estimate_tokens(None) == 0
    assert estimate_tokens("") == plan_hits([])["used_tokens_estimate"]
    assert estimate_tokens("abcd") == 1


"""Hidden tests for context_budget.plan_hits positive integer bounds."""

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
