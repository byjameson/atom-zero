"""Hidden tests for curiosity.propose_from_gaps non-positive limit handling."""
from __future__ import annotations

import pytest

from atomzero.curiosity import CuriosityError, propose_from_gaps
from atomzero.knowledge_gaps import KnowledgeGapStore
from atomzero.research_queue import ResearchQueue


@pytest.mark.parametrize("limit", [0, -1, -5, -25])
def test_nonpositive_limit_proposes_nothing(tmp_path, limit):
    gaps = KnowledgeGapStore(tmp_path / f"v214_gaps_{abs(limit)}.json")
    queue = ResearchQueue(tmp_path / f"v214_queue_{abs(limit)}.json")
    gaps.add("Question one?")
    gaps.add("Question two?")
    result = propose_from_gaps(gaps, queue, limit=limit)
    assert result["proposed"] == []
    assert result["skipped"] == []
    assert queue.list() == []
    assert {gap["status"] for gap in gaps.list()} == {"pending"}


def test_nonpositive_limit_does_not_mutate_gaps_or_queue():
    class _V214Gaps:
        def __init__(self):
            self.mark_calls = []

        def list(self):
            return [{"id": "g0001", "query": "Question?",
                     "status": "pending", "count": 1}]

        def mark_proposed(self, gid, rid):
            self.mark_calls.append((gid, rid))
            return {"id": gid}

    class _V214Queue:
        def __init__(self):
            self.add_calls = []

        def add(self, *args, **kwargs):
            self.add_calls.append((args, kwargs))
            return {"id": "r0001"}

    gaps = _V214Gaps()
    queue = _V214Queue()
    result = propose_from_gaps(gaps, queue, limit=0)
    assert result["proposed"] == []
    assert queue.add_calls == []
    assert gaps.mark_calls == []


def test_control_positive_limit_and_count_order_unchanged(tmp_path):
    gaps = KnowledgeGapStore(tmp_path / "v214_order_gaps.json")
    queue = ResearchQueue(tmp_path / "v214_order_queue.json")
    gaps.add("Question alpha?")
    for _ in range(3):
        gaps.add("Question bravo?")
    for _ in range(2):
        gaps.add("Question charlie?")
    result = propose_from_gaps(gaps, queue, limit=2)
    assert [item["research"]["topic"] for item in result["proposed"]] == [
        "Question bravo?", "Question charlie?"]
    assert len(queue.list()) == 2
    statuses = {gap["query"]: gap["status"] for gap in gaps.list()}
    assert statuses["Question bravo?"] == "proposed"
    assert statuses["Question charlie?"] == "proposed"
    assert statuses["Question alpha?"] == "pending"


def test_control_large_limit_is_capped_at_ten(tmp_path):
    gaps = KnowledgeGapStore(tmp_path / "v214_cap_gaps.json")
    queue = ResearchQueue(tmp_path / "v214_cap_queue.json")
    for index in range(12):
        gaps.add(f"Unique question number {index}?")
    result = propose_from_gaps(gaps, queue, limit=100)
    assert len(result["proposed"]) == 10
    assert len(queue.list()) == 10


def test_control_min_count_filtering_unchanged(tmp_path):
    gaps = KnowledgeGapStore(tmp_path / "v214_min_gaps.json")
    queue = ResearchQueue(tmp_path / "v214_min_queue.json")
    gaps.add("Repeated question?")
    gaps.add("Repeated question?")
    gaps.add("Single question?")
    result = propose_from_gaps(gaps, queue, limit=3, min_count=2)
    assert [item["research"]["topic"] for item in result["proposed"]] == [
        "Repeated question?"]


def test_control_invalid_pages_still_rejected(tmp_path):
    gaps = KnowledgeGapStore(tmp_path / "v214_pages_gaps.json")
    queue = ResearchQueue(tmp_path / "v214_pages_queue.json")
    gaps.add("Question?")
    for pages in (0, 6):
        with pytest.raises(CuriosityError):
            propose_from_gaps(gaps, queue, limit=1, pages=pages)
