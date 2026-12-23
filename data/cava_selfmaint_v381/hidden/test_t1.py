"""Hidden tests for curiosity.propose_from_gaps non-finite integer arguments.

Defect: propose_from_gaps converts limit/min_count/pages with int() inside
try/except (TypeError, ValueError). Non-finite floats such as float("inf") and
float("-inf") raise OverflowError from int(), escaping instead of raising the
documented CuriosityError for malformed integer arguments.
"""
from __future__ import annotations

import pytest

from atomzero.curiosity import CuriosityError, propose_from_gaps


class _Gaps:
    def __init__(self, items=None):
        self.items = list(items if items is not None else [{
            "id": "g0001", "query": "What is X?", "status": "pending",
            "count": 1,
        }])
        self.list_calls = 0
        self.mark_calls = []

    def list(self):
        self.list_calls += 1
        return [dict(item) for item in self.items]

    def mark_proposed(self, gid, rid):
        self.mark_calls.append((gid, rid))
        return {"id": gid, "research_id": rid}


class _Queue:
    def __init__(self):
        self.add_calls = []
        self.reject_calls = []

    def add(self, *args, **kwargs):
        self.add_calls.append((args, kwargs))
        return {"id": "r0001"}

    def reject(self, rid):
        self.reject_calls.append(rid)
        return {}


@pytest.mark.parametrize("kwargs", [
    {"limit": float("inf")},
    {"limit": float("-inf")},
    {"min_count": float("inf")},
    {"min_count": float("-inf")},
    {"pages": float("inf")},
    {"pages": float("-inf")},
])
def test_nonfinite_integer_arguments_raise_curiosity_error(kwargs):
    gaps = _Gaps()
    queue = _Queue()
    with pytest.raises(CuriosityError):
        propose_from_gaps(gaps, queue, **kwargs)
    assert gaps.list_calls == 0
    assert queue.add_calls == []
    assert gaps.mark_calls == []


def test_control_malformed_non_numeric_arguments_raise_curiosity_error():
    for kwargs in (
        {"limit": "bad"}, {"limit": None}, {"limit": float("nan")},
        {"min_count": "x"}, {"min_count": None},
        {"pages": "bad"}, {"pages": float("nan")},
    ):
        with pytest.raises(CuriosityError):
            propose_from_gaps(_Gaps(), _Queue(), **kwargs)


def test_control_valid_numeric_strings_still_propose():
    gaps = _Gaps()
    queue = _Queue()
    result = propose_from_gaps(
        gaps, queue, limit="1", min_count="1", pages="2")
    assert len(result["proposed"]) == 1
    assert queue.add_calls == [
        (("What is X?", "en", 2),
         {"kind": "curiosity", "origin_id": "g0001"})]
    assert gaps.mark_calls == [("g0001", "r0001")]


def test_control_large_limit_is_capped_at_ten():
    items = [{
        "id": f"g{index:04d}", "query": f"Unique question {index}?",
        "status": "pending", "count": 1,
    } for index in range(12)]
    gaps = _Gaps(items)
    queue = _Queue()
    result = propose_from_gaps(gaps, queue, limit=100)
    assert len(result["proposed"]) == 10
    assert len(queue.add_calls) == 10


def test_control_pages_range_is_still_validated():
    for pages in (0, 6):
        with pytest.raises(CuriosityError):
            propose_from_gaps(_Gaps(), _Queue(), pages=pages)
