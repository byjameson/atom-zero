"""Hidden tests for FeedbackStore.stats reserved 'total' status collision.

Defect: stats() builds {"total": len(items), **counts}. The status counts are
expanded after the aggregate total, so a persisted item whose status string is
literally "total" overwrites the reserved aggregate total field. stats() then
reports the number of items with status "total" as the total number of items,
breaking accounting while other normal status counts remain visible.
"""
from __future__ import annotations

import json

from atomzero.feedback import FeedbackStore


def _store(tmp_path, name, entries):
    path = tmp_path / name
    path.write_text(json.dumps(entries), encoding="utf-8")
    return FeedbackStore(path)


def test_stats_total_survives_total_status_with_pending(tmp_path):
    store = _store(tmp_path, "mixed.json", [
        {"id": "f0001", "status": "total"},
        {"id": "f0002", "status": "pending"},
        {"id": "f0003", "status": "pending"},
    ])
    stats = store.stats()
    assert stats["total"] == 3
    assert stats["pending"] == 2


def test_stats_total_survives_total_status_with_mixed_statuses(tmp_path):
    store = _store(tmp_path, "mixed2.json", [
        {"id": "f0001", "status": "total"},
        {"id": "f0002", "status": "approved"},
        {"id": "f0003", "status": "rejected"},
    ])
    stats = store.stats()
    assert stats["total"] == 3
    assert stats["approved"] == 1
    assert stats["rejected"] == 1


def test_stats_total_survives_multiple_total_status_items(tmp_path):
    store = _store(tmp_path, "multi.json", [
        {"id": "f0001", "status": "total"},
        {"id": "f0002", "status": "total"},
        {"id": "f0003", "status": "pending"},
    ])
    stats = store.stats()
    assert stats["total"] == 3
    assert stats["pending"] == 1


def test_stats_total_survives_total_status_with_single_other_item(tmp_path):
    store = _store(tmp_path, "pair.json", [
        {"id": "f0001", "status": "pending"},
        {"id": "f0002", "status": "total"},
    ])
    stats = store.stats()
    assert stats["total"] == 2
    assert stats["pending"] == 1


def test_control_empty_store_stats(tmp_path):
    store = _store(tmp_path, "empty.json", [])
    assert store.stats() == {"total": 0}


def test_control_normal_status_counts(tmp_path):
    store = _store(tmp_path, "normal.json", [
        {"id": "f0001", "status": "pending"},
        {"id": "f0002", "status": "pending"},
        {"id": "f0003", "status": "approved"},
        {"id": "f0004", "status": "rejected"},
    ])
    assert store.stats() == {
        "total": 4, "pending": 2, "approved": 1, "rejected": 1}


def test_control_missing_status_counts_as_unknown(tmp_path):
    store = _store(tmp_path, "unknown.json", [
        {"id": "f0001"},
        {"id": "f0002", "status": "pending"},
    ])
    stats = store.stats()
    assert stats["total"] == 2
    assert stats["unknown"] == 1
    assert stats["pending"] == 1


def test_control_stats_reloads_external_changes(tmp_path):
    path = tmp_path / "reload.json"
    path.write_text(json.dumps([
        {"id": "f0001", "status": "pending"},
    ]), encoding="utf-8")
    store = FeedbackStore(path)
    assert store.stats() == {"total": 1, "pending": 1}
    path.write_text(json.dumps([
        {"id": "f0001", "status": "pending"},
        {"id": "f0002", "status": "approved"},
    ]), encoding="utf-8")
    stats = store.stats()
    assert stats["total"] == 2
    assert stats["pending"] == 1
    assert stats["approved"] == 1
