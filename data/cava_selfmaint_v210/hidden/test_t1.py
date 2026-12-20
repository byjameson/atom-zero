"""Hidden tests for doc_memory.diverse_hits non-positive limit handling."""
from __future__ import annotations

import pytest

from atomzero.doc_memory import diverse_hits

HITS = [
    {"source": "a", "chunk": "The launch code is L-7781."},
    {"source": "a", "chunk": "The launch code is L-7781."},
    {"source": "a", "chunk": "Another launch note."},
    {"source": "b", "chunk": "The warranty code is W-9000."},
]


@pytest.mark.parametrize("limit", [0, -1, -5])
def test_diverse_hits_nonpositive_limit_returns_empty(limit):
    assert diverse_hits(HITS, limit=limit) == []


def test_control_empty_hits_with_nonpositive_limit_returns_empty():
    assert diverse_hits([], limit=0) == []
    assert diverse_hits([], limit=-1) == []


def test_control_positive_limit_and_per_source_unchanged():
    selected = diverse_hits(HITS, limit=3, per_source=2)
    assert [hit["source"] for hit in selected] == ["a", "a", "b"]
    assert diverse_hits(HITS, limit=1) == [HITS[0]]
    assert diverse_hits(HITS, limit=2, per_source=1) == [
        HITS[0], HITS[3]]


def test_control_dedupe_and_order_are_unchanged():
    hits = [
        {"source": "a", "chunk": "Alpha one."},
        {"source": "a", "chunk": "  alpha   ONE. "},
        {"source": "b", "chunk": "Beta two."},
    ]
    assert diverse_hits(hits, limit=5) == [hits[0], hits[2]]


def test_control_zero_per_source_still_returns_empty():
    assert diverse_hits(HITS, limit=3, per_source=0) == []
