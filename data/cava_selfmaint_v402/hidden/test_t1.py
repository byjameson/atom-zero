"""Hidden audit60 tests 3/4: KnowledgeGapStore._next_id oversized stored ids.

Target: atomzero/knowledge_gaps.py::KnowledgeGapStore._next_id(). Stored gap
ids are matched with r"g(\\d+)" and converted with int() without protection.
A persisted index containing an id with more than Python's integer-string
digit limit (for example "g" followed by 5000 digits) makes int() raise
ValueError, so add() cannot allocate a new id and crashes instead of treating
that stored id as unusable metadata. Oversized numeric ids must be ignored when
choosing the next id (like other non-matching ids), while normal g<N> ids keep
their existing 4-digit formatting behavior.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import json

import pytest

from atomzero.knowledge_gaps import KnowledgeGapStore


HUGE_ID = "g" + "9" * 5000
HUGE_ZERO_ID = "g" + "0" * 5000


def _seed(path, items):
    path.write_text(json.dumps(items, indent=2), encoding="utf-8")
    return KnowledgeGapStore(path)


def _gap(item_id, query="stored question", status="pending"):
    return {"id": item_id, "query": query, "status": status, "count": 1}


# ---------------------------------------------------------------- defects

def test_defect_add_after_oversized_stored_id_does_not_raise(tmp_path):
    path = tmp_path / "gaps.json"
    store = _seed(path, [_gap(HUGE_ID, "old question")])
    added = store.add("brand new question")
    assert added["id"] == "g0001"
    assert added["query"] == "brand new question"


def test_defect_next_id_ignores_oversized_stored_id(tmp_path):
    path = tmp_path / "gaps.json"
    store = _seed(path, [_gap(HUGE_ID, "old question")])
    assert store._next_id() == "g0001"


def test_defect_oversized_id_with_valid_ids_uses_highest_valid(tmp_path):
    path = tmp_path / "gaps.json"
    store = _seed(path, [
        _gap(HUGE_ID, "oversized"),
        _gap("g0002", "valid two"),
        _gap("g0007", "valid seven"),
        _gap("gap", "not numeric"),
        _gap(None, "missing id"),
        _gap(5, "integer id"),
        _gap("G0009", "uppercase"),
    ])
    added = store.add("fresh question")
    assert added["id"] == "g0008"
    ids = [item["id"] for item in KnowledgeGapStore(path).list()]
    assert "g0008" in ids
    assert HUGE_ID in ids


def test_defect_leading_zero_oversized_id_is_skipped(tmp_path):
    path = tmp_path / "gaps.json"
    store = _seed(path, [_gap(HUGE_ZERO_ID), _gap("g0004")])
    assert store.add("another question")["id"] == "g0005"


def test_defect_multiple_oversized_ids_are_skipped(tmp_path):
    path = tmp_path / "gaps.json"
    store = _seed(path, [
        _gap("g" + "1" * 4500),
        _gap("g" + "8" * 6000),
        _gap("g0010"),
    ])
    assert store.add("post many")["id"] == "g0011"


def test_defect_next_id_after_add_remains_usable(tmp_path):
    path = tmp_path / "gaps.json"
    store = _seed(path, [_gap(HUGE_ID)])
    first = store.add("first new")
    assert first["id"] == "g0001"
    assert store._next_id() == "g0002"
    second = store.add("second new")
    assert second["id"] == "g0002"


def test_defect_oversized_id_persists_new_item(tmp_path):
    path = tmp_path / "gaps.json"
    store = _seed(path, [_gap(HUGE_ID, "old question")])
    store.add("saved question")
    reopened = KnowledgeGapStore(path)
    queries = {item.get("query"): item.get("id") for item in reopened.list()}
    assert queries["old question"] == HUGE_ID
    assert queries["saved question"] == "g0001"


# ---------------------------------------------------------------- controls

def test_control_empty_store_next_id_and_add(tmp_path):
    store = KnowledgeGapStore(tmp_path / "gaps.json")
    assert store._next_id() == "g0001"
    assert store.add("first question")["id"] == "g0001"


def test_control_valid_ids_increment_highest(tmp_path):
    path = tmp_path / "gaps.json"
    store = _seed(path, [_gap("g0001"), _gap("g0007"), _gap("g0003")])
    assert store._next_id() == "g0008"
    assert store.add("next question")["id"] == "g0008"


def test_control_nonmatching_ids_are_ignored(tmp_path):
    path = tmp_path / "gaps.json"
    store = _seed(path, [
        _gap("gx"), _gap("123"), _gap("g"), _gap(""), _gap(None),
        _gap(12), _gap("G0009"), _gap("g-3"), _gap("g 4"),
    ])
    assert store._next_id() == "g0001"
    assert store.add("question")["id"] == "g0001"


def test_control_five_digit_id_formatting_unchanged(tmp_path):
    path = tmp_path / "gaps.json"
    store = _seed(path, [_gap("g12345")])
    assert store._next_id() == "g12346"


def test_control_duplicate_query_still_increments_count(tmp_path):
    path = tmp_path / "gaps.json"
    store = KnowledgeGapStore(path)
    first = store.add("Ankara weather")
    second = store.add("  Ankara weather  ")
    assert second["id"] == first["id"] == "g0001"
    assert second["count"] == 2
    assert len(KnowledgeGapStore(path).list()) == 1


def test_control_reopen_store_next_id(tmp_path):
    path = tmp_path / "gaps.json"
    store = KnowledgeGapStore(path)
    store.add("one")
    store.add("two")
    reopened = KnowledgeGapStore(path)
    assert reopened._next_id() == "g0003"
