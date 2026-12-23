"""Hidden tests for knowledge_gaps.KnowledgeGapStore.add non-finite counts.

Defect: add() coerces a persisted duplicate gap's count with int(...) inside
try/except (TypeError, ValueError). A valid JSON number such as 1e400 parses
to float("inf"), and int(float("inf")) raises OverflowError, escaping the
documented fallback to 1 instead of incrementing the duplicate to 2.
"""
from __future__ import annotations

import json

from atomzero.knowledge_gaps import KnowledgeGapStore


def _seed(path, count_literal, query="hello", status="pending", extra=None):
    payload = {
        "id": "g0001",
        "query": query,
        "status": status,
        "count": "__COUNT__",
    }
    if extra:
        payload.update(extra)
    text = json.dumps(payload).replace('"__COUNT__"', count_literal)
    path.write_text("[" + text + "]", encoding="utf-8")


def test_add_increments_overflowing_count_to_two(tmp_path):
    path = tmp_path / "gaps.json"
    _seed(path, "1e400")
    store = KnowledgeGapStore(path)
    result = store.add("hello")
    assert result["id"] == "g0001"
    assert result["count"] == 2
    assert result["status"] == "pending"


def test_add_handles_negative_overflowing_count(tmp_path):
    path = tmp_path / "gaps.json"
    _seed(path, "-1e400")
    store = KnowledgeGapStore(path)
    result = store.add("hello")
    assert result["id"] == "g0001"
    assert result["count"] == 2


def test_add_persists_repaired_count(tmp_path):
    path = tmp_path / "gaps.json"
    _seed(path, "1e400")
    store = KnowledgeGapStore(path)
    store.add("hello")
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data[0]["count"] == 2
    reopened = KnowledgeGapStore(path)
    assert reopened.get("g0001")["count"] == 2


def test_overflowing_count_dedupe_is_case_insensitive(tmp_path):
    path = tmp_path / "gaps.json"
    _seed(path, "1e400", query="Hello World")
    store = KnowledgeGapStore(path)
    result = store.add("  hello   world ")
    assert result["count"] == 2
    assert result["query"] == "Hello World"


def test_overflowing_count_updates_session_id(tmp_path):
    path = tmp_path / "gaps.json"
    _seed(path, "1e400", extra={"session_id": "old"})
    store = KnowledgeGapStore(path)
    result = store.add("hello", session_id="new")
    assert result["count"] == 2
    assert result["session_id"] == "new"


def test_overflowing_count_preserves_other_fields(tmp_path):
    path = tmp_path / "gaps.json"
    _seed(path, "1e400", extra={
        "reason": "manual",
        "first_seen": "2026-01-01T00:00:00",
    })
    store = KnowledgeGapStore(path)
    result = store.add("hello")
    assert result["count"] == 2
    assert result["reason"] == "manual"
    assert result["first_seen"] == "2026-01-01T00:00:00"
    assert result["last_seen"]


def test_control_none_count_still_treated_as_one(tmp_path):
    path = tmp_path / "gaps.json"
    _seed(path, "null")
    store = KnowledgeGapStore(path)
    assert store.add("hello")["count"] == 2


def test_control_normal_count_increments(tmp_path):
    path = tmp_path / "gaps.json"
    _seed(path, "3")
    store = KnowledgeGapStore(path)
    assert store.add("hello")["count"] == 4


def test_control_non_pending_duplicate_is_not_incremented(tmp_path):
    path = tmp_path / "gaps.json"
    _seed(path, "1e400", status="dismissed")
    store = KnowledgeGapStore(path)
    result = store.add("hello")
    assert result["id"] == "g0002"
    assert result["count"] == 1


def test_control_new_query_gets_count_one(tmp_path):
    path = tmp_path / "gaps.json"
    _seed(path, "1e400", query="other")
    store = KnowledgeGapStore(path)
    result = store.add("hello")
    assert result["id"] == "g0002"
    assert result["count"] == 1
