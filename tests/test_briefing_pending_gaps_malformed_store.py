"""Hidden audit82 tests: briefing._pending_gaps malformed gap store.

Target: atomzero/briefing.py::_pending_gaps. The gaps.list() result is assumed
to be an iterable of dicts: None raises TypeError, strings/dicts iterate
non-dict entries and crash on .get, and None/non-dict entries crash. Malformed
stores and entries must safely yield [] / filtered pending dicts; valid lists
and tuples of pending dicts are preserved in order.
"""
from __future__ import annotations

from atomzero.briefing import _pending_gaps, build_briefing


class _Gaps:
    def __init__(self, items):
        self.items = items

    def list(self):
        return self.items


class _BoomGaps:
    def list(self):
        raise RuntimeError("boom")


class _NoList:
    pass


# ---------------------------------------------------------------- defects

def test_defect_none_items_returns_empty():
    assert _pending_gaps(_Gaps(None)) == []


def test_defect_string_items_returns_empty():
    assert _pending_gaps(_Gaps("x")) == []
    assert _pending_gaps(_Gaps("pending")) == []


def test_defect_dict_items_returns_empty():
    assert _pending_gaps(_Gaps({"status": "pending"})) == []


def test_defect_none_and_scalar_entries_filtered():
    pending = {"status": "pending", "query": "q"}
    items = [None, 1, "pending", ["pending"], pending]
    assert _pending_gaps(_Gaps(items)) == [pending]


def test_defect_missing_list_method_returns_empty():
    assert _pending_gaps(_NoList()) == []


def test_defect_build_briefing_with_malformed_gap_store():
    brief = build_briefing({"tasks": []}, _Gaps(None), None)
    assert brief["pending_gaps"] == []
    assert brief["pending_gap_count"] == 0


# ---------------------------------------------------------------- controls

def test_list_raises_returns_empty():
    assert _pending_gaps(_BoomGaps()) == []


def test_valid_list_pending_preserved_in_order():
    first = {"id": "a", "status": "pending", "query": "one"}
    second = {"id": "b", "status": "pending", "query": "two"}
    done = {"id": "x", "status": "done"}
    assert _pending_gaps(_Gaps([done, first, second])) == [first, second]


def test_non_pending_statuses_excluded():
    statuses = ("known", "dismissed", "proposed", "open", "")
    items = [{"id": str(i), "status": status}
             for i, status in enumerate(statuses)]
    assert _pending_gaps(_Gaps(items)) == []


def test_missing_or_none_status_excluded():
    items = [{"id": "a"}, {"id": "b", "status": None}]
    assert _pending_gaps(_Gaps(items)) == []


def test_tuple_items_accepted():
    done = {"id": "x", "status": "done"}
    pending = {"id": "t", "status": "pending"}
    assert _pending_gaps(_Gaps((done, pending))) == [pending]


def test_none_gaps_returns_empty_unchanged():
    assert _pending_gaps(None) == []
