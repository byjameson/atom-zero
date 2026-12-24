"""Hidden audit85 tests: curiosity.propose_from_gaps non-finite gap count.

Target region: atomzero/curiosity.py::propose_from_gaps (lines 36:39).
`gap_count()` catches only `(TypeError, ValueError)` around `int(count)`;
non-finite floats / Decimal Infinity raise OverflowError instead of falling
back to count 1. Base tests below fail with OverflowError; controls pass.
"""
from __future__ import annotations

from decimal import Decimal

from atomzero.curiosity import propose_from_gaps


class FakeGaps:
    def __init__(self, gaps):
        self._gaps = gaps
        self.proposed = []

    def list(self):
        return list(self._gaps)

    def mark_proposed(self, gap_id, item_id):
        self.proposed.append((gap_id, item_id))
        return {"id": gap_id, "status": "proposed", "item_id": item_id}


class FakeQueue:
    def __init__(self, fail=False):
        self.fail = fail
        self.items = []

    def add(self, *args, **kwargs):
        if self.fail:
            raise ValueError("queue unavailable")
        item = {"id": f"r{len(self.items) + 1}", "args": list(args), **kwargs}
        self.items.append(item)
        return item


def _gap(gap_id, count, first_seen="2026-01-01"):
    return {
        "id": gap_id,
        "query": f"question {gap_id}",
        "status": "pending",
        "count": count,
        "first_seen": first_seen,
    }


def test_inf_count_falls_back_to_one_and_is_proposed():
    gaps, queue = FakeGaps([_gap("g1", float("inf"))]), FakeQueue()
    result = propose_from_gaps(gaps, queue, min_count=1)
    assert [item["gap"]["id"] for item in result["proposed"]] == ["g1"]
    assert result["skipped"] == []


def test_negative_inf_count_falls_back_to_one_and_is_proposed():
    gaps, queue = FakeGaps([_gap("g1", float("-inf"))]), FakeQueue()
    result = propose_from_gaps(gaps, queue, min_count=1)
    assert [item["gap"]["id"] for item in result["proposed"]] == ["g1"]


def test_decimal_infinity_count_falls_back_to_one_and_is_proposed():
    gaps, queue = FakeGaps([_gap("g1", Decimal("Infinity"))]), FakeQueue()
    result = propose_from_gaps(gaps, queue, min_count=1)
    assert [item["gap"]["id"] for item in result["proposed"]] == ["g1"]


def test_decimal_negative_infinity_count_falls_back_to_one():
    gaps, queue = FakeGaps([_gap("g1", Decimal("-Infinity"))]), FakeQueue()
    result = propose_from_gaps(gaps, queue, min_count=1)
    assert [item["gap"]["id"] for item in result["proposed"]] == ["g1"]


def test_inf_count_is_excluded_when_min_count_is_two():
    gaps, queue = FakeGaps([_gap("g1", float("inf"))]), FakeQueue()
    result = propose_from_gaps(gaps, queue, min_count=2)
    assert result["proposed"] == []
    assert queue.items == []


def test_negative_inf_count_is_excluded_when_min_count_is_two():
    gaps, queue = FakeGaps([_gap("g1", float("-inf"))]), FakeQueue()
    result = propose_from_gaps(gaps, queue, min_count=2)
    assert result["proposed"] == []


def test_decimal_infinity_count_is_excluded_when_min_count_is_two():
    gaps, queue = FakeGaps([_gap("g1", Decimal("Infinity"))]), FakeQueue()
    result = propose_from_gaps(gaps, queue, min_count=2)
    assert result["proposed"] == []


def test_mixed_counts_order_treats_nonfinite_values_as_one():
    gaps = FakeGaps([
        _gap("a", 3, "2026-01-01"),
        _gap("b", float("inf"), "2026-01-03"),
        _gap("c", 2, "2026-01-02"),
        _gap("d", Decimal("-Infinity"), "2026-01-04"),
    ])
    result = propose_from_gaps(gaps, FakeQueue(), limit=10, min_count=1)
    assert [item["gap"]["id"] for item in result["proposed"]] == ["a", "c", "b", "d"]


def test_nan_count_falls_back_to_one():
    gaps, queue = FakeGaps([_gap("g1", float("nan"))]), FakeQueue()
    result = propose_from_gaps(gaps, queue, min_count=1)
    assert [item["gap"]["id"] for item in result["proposed"]] == ["g1"]


def test_string_count_falls_back_to_one():
    gaps, queue = FakeGaps([_gap("g1", "not-a-number")]), FakeQueue()
    result = propose_from_gaps(gaps, queue, min_count=1)
    assert [item["gap"]["id"] for item in result["proposed"]] == ["g1"]


def test_missing_count_defaults_to_one():
    gap = _gap("g1", 1)
    gap.pop("count")
    result = propose_from_gaps(FakeGaps([gap]), FakeQueue(), min_count=1)
    assert [item["gap"]["id"] for item in result["proposed"]] == ["g1"]


def test_queue_failure_skips_inf_count_gap_cleanly():
    gaps, queue = FakeGaps([_gap("g1", float("inf"))]), FakeQueue(fail=True)
    result = propose_from_gaps(gaps, queue, min_count=1)
    assert result["proposed"] == []
    assert [entry["gap"] for entry in result["skipped"]] == ["g1"]
    assert "queue unavailable" in result["skipped"][0]["error"]
