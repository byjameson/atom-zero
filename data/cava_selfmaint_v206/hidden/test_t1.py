"""Hidden tests for doc_memory.dedupe_hits stopword-only and limit handling."""
from __future__ import annotations

from atomzero.doc_memory import dedupe_hits


def test_dedupe_hits_suppresses_identical_stopword_only_chunks():
    hits = [
        {"chunk": "the and of", "source": "header-a"},
        {"chunk": "the and of", "source": "header-b"},
        {"chunk": "alpha beta gamma", "source": "body"},
    ]
    selected = dedupe_hits(hits)
    assert [hit["source"] for hit in selected] == ["header-a", "body"]


def test_dedupe_hits_normalizes_whitespace_case_for_stopword_chunks():
    hits = [
        {"chunk": "The  and of", "source": "a"},
        {"chunk": "the and   of", "source": "b"},
        {"chunk": "a an the", "source": "c"},
    ]
    selected = dedupe_hits(hits)
    assert [hit["source"] for hit in selected] == ["a", "c"]


def test_dedupe_hits_keeps_distinct_stopword_only_chunks():
    hits = [
        {"chunk": "the and of", "source": "a"},
        {"chunk": "a an the", "source": "b"},
    ]
    selected = dedupe_hits(hits)
    assert [hit["source"] for hit in selected] == ["a", "b"]


def test_dedupe_hits_limit_zero_or_negative_returns_empty():
    hits = [
        {"chunk": "alpha beta gamma", "source": "a"},
        {"chunk": "delta epsilon zeta", "source": "b"},
    ]
    assert dedupe_hits(hits, limit=0) == []
    assert dedupe_hits(hits, limit=-1) == []
    assert dedupe_hits([], limit=0) == []


def test_dedupe_hits_positive_limit_still_caps_results():
    hits = [
        {"chunk": "alpha beta gamma", "source": "a"},
        {"chunk": "delta epsilon zeta", "source": "b"},
        {"chunk": "eta theta iota", "source": "c"},
    ]
    assert [hit["source"] for hit in dedupe_hits(hits, limit=1)] == ["a"]
    assert [hit["source"] for hit in dedupe_hits(hits, limit=2)] == ["a", "b"]
    assert len(dedupe_hits(hits)) == 3


def test_control_near_duplicates_and_empty_input_are_unchanged():
    hits = [
        {"chunk": "The launch code is L-7781.", "source": "a"},
        {"chunk": "The launch code is L-7781", "source": "b"},
        {"chunk": "Warranty period is 24 months.", "source": "c"},
    ]
    selected = dedupe_hits(hits)
    assert [hit["source"] for hit in selected] == ["a", "c"]
    assert dedupe_hits([]) == []
