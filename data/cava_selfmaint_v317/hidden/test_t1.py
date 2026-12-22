"""Hidden tests for KnowledgeGapStore.stats reserved 'total' status collision.

Defect: stats() builds {"total": sum(counts.values()), **counts}. The status
counts are expanded after the aggregate total, so a persisted gap whose status
string is literally "total" overwrites the reserved aggregate total field.
stats() then reports the number of "total"-status items as the total item
count while other status counts remain visible.
"""
from __future__ import annotations

import json

from atomzero.knowledge_gaps import KnowledgeGapStore


def _store(tmp_path, name, entries):
    path = tmp_path / name
    path.write_text(json.dumps(entries), encoding="utf-8")
    return KnowledgeGapStore(path)


def test_stats_total_survives_total_status_with_pending(tmp_path):
    store = _store(tmp_path, "mixed.json", [
        {"id": "g0001", "query": "one", "status": "total"},
        {"id": "g0002", "query": "two", "status": "pending"},
        {"id": "g0003", "query": "three", "status": "pending"},
    ])
    stats = store.stats()
    assert stats["total"] == 3
    assert stats["pending"] == 2


def test_stats_total_survives_total_status_with_known_and_learned(tmp_path):
    store = _store(tmp_path, "mixed2.json", [
        {"id": "g0001", "query": "one", "status": "total"},
        {"id": "g0002", "query": "two", "status": "known"},
        {"id": "g0003", "query": "three", "status": "learned"},
    ])
    stats = store.stats()
    assert stats["total"] == 3
    assert stats["known"] == 1
    assert stats["learned"] == 1


def test_stats_total_survives_multiple_total_status_items(tmp_path):
    store = _store(tmp_path, "multi.json", [
        {"id": "g0001", "query": "one", "status": "total"},
        {"id": "g0002", "query": "two", "status": "total"},
        {"id": "g0003", "query": "three", "status": "pending"},
    ])
    stats = store.stats()
    assert stats["total"] == 3
    assert stats["pending"] == 1


def test_stats_total_survives_total_status_with_missing_status(tmp_path):
    store = _store(tmp_path, "missing.json", [
        {"id": "g0001", "query": "one", "status": "total"},
        {"id": "g0002", "query": "two"},
    ])
    stats = store.stats()
    assert stats["total"] == 2
    assert stats["unknown"] == 1


def test_stats_total_equals_item_count_for_total_status_pair(tmp_path):
    store = _store(tmp_path, "pair.json", [
        {"id": "g0001", "query": "one", "status": "pending"},
        {"id": "g0002", "query": "two", "status": "total"},
    ])
    stats = store.stats()
    assert stats["total"] == 2
    assert stats["total"] == len(store.list())


def test_control_empty_store_stats(tmp_path):
    store = _store(tmp_path, "empty.json", [])
    assert store.stats() == {"total": 0}


def test_control_normal_status_counts(tmp_path):
    store = _store(tmp_path, "normal.json", [
        {"id": "g0001", "query": "one", "status": "pending"},
        {"id": "g0002", "query": "two", "status": "pending"},
        {"id": "g0003", "query": "three", "status": "proposed"},
        {"id": "g0004", "query": "four", "status": "dismissed"},
    ])
    assert store.stats() == {
        "total": 4, "pending": 2, "proposed": 1, "dismissed": 1}


def test_control_missing_status_counts_as_unknown(tmp_path):
    store = _store(tmp_path, "unknown.json", [
        {"id": "g0001", "query": "one"},
        {"id": "g0002", "query": "two", "status": "pending"},
    ])
    stats = store.stats()
    assert stats["total"] == 2
    assert stats["unknown"] == 1
    assert stats["pending"] == 1


def test_control_stats_reloads_external_changes(tmp_path):
    path = tmp_path / "reload.json"
    path.write_text(json.dumps([
        {"id": "g0001", "query": "one", "status": "pending"},
    ]), encoding="utf-8")
    store = KnowledgeGapStore(path)
    assert store.stats() == {"total": 1, "pending": 1}
    path.write_text(json.dumps([
        {"id": "g0001", "query": "one", "status": "pending"},
        {"id": "g0002", "query": "two", "status": "known"},
    ]), encoding="utf-8")
    stats = store.stats()
    assert stats["total"] == 2
    assert stats["pending"] == 1
    assert stats["known"] == 1


def test_control_store_lifecycle_stats(tmp_path):
    store = KnowledgeGapStore(tmp_path / "life.json")
    first = store.add("What is the launch code?")
    second = store.add("What is the capital of France?")
    assert store.stats() == {"total": 2, "pending": 2}
    store.mark_proposed(first["id"], "r0001")
    store.mark_known(second["id"], "notes.txt")
    assert store.stats() == {"total": 2, "proposed": 1, "known": 1}


def test_control_dismissed_and_learned_counts(tmp_path):
    store = _store(tmp_path, "resolved.json", [
        {"id": "g0001", "query": "one", "status": "dismissed"},
        {"id": "g0002", "query": "two", "status": "learned"},
        {"id": "g0003", "query": "three", "status": "learned"},
    ])
    stats = store.stats()
    assert stats["total"] == 3
    assert stats["dismissed"] == 1
    assert stats["learned"] == 2


def test_control_stats_uses_status_string_default_unknown(tmp_path):
    store = _store(tmp_path, "default.json", [
        {"id": "g0001", "query": "one", "status": "pending"},
        {"id": "g0002", "query": "two", "status": "pending"},
        {"id": "g0003", "query": "three", "status": "pending"},
    ])
    assert store.stats() == {"total": 3, "pending": 3}
