"""Hidden tests for ResearchQueue.stats reserved 'total' status collision.

Defect: stats() builds {"total": len(items), **counts}. The status counts are
expanded after the aggregate total, so a persisted queue item whose status
string is literally "total" overwrites the reserved aggregate total field.
stats() then reports the number of "total"-status items as the total item
count while other status counts remain visible.
"""
from __future__ import annotations

import json

from atomzero.research_queue import ResearchQueue


def _queue(tmp_path, name, entries):
    path = tmp_path / name
    path.write_text(json.dumps(entries), encoding="utf-8")
    return ResearchQueue(path)


def _entry(item_id: str, status=None):
    row = {"id": item_id, "topic": item_id, "status": status}
    if status is None:
        row.pop("status")
    return row


def test_stats_total_survives_total_status_with_pending(tmp_path):
    queue = _queue(tmp_path, "mixed.json", [
        _entry("r0001", "total"),
        _entry("r0002", "pending"),
        _entry("r0003", "pending"),
    ])
    stats = queue.stats()
    assert stats["total"] == 3
    assert stats["pending"] == 2


def test_stats_total_survives_total_status_with_mixed_statuses(tmp_path):
    queue = _queue(tmp_path, "mixed2.json", [
        _entry("r0001", "total"),
        _entry("r0002", "done"),
        _entry("r0003", "error"),
    ])
    stats = queue.stats()
    assert stats["total"] == 3
    assert stats["done"] == 1
    assert stats["error"] == 1


def test_stats_total_survives_multiple_total_status_items(tmp_path):
    queue = _queue(tmp_path, "multi.json", [
        _entry("r0001", "total"),
        _entry("r0002", "total"),
        _entry("r0003", "pending"),
    ])
    stats = queue.stats()
    assert stats["total"] == 3
    assert stats["pending"] == 1


def test_stats_total_survives_total_status_with_single_other_item(tmp_path):
    queue = _queue(tmp_path, "pair.json", [
        _entry("r0001", "pending"),
        _entry("r0002", "total"),
    ])
    stats = queue.stats()
    assert stats["total"] == 2
    assert stats["pending"] == 1


def test_stats_total_equals_item_count_for_total_status_pair(tmp_path):
    queue = _queue(tmp_path, "pair2.json", [
        _entry("r0001", "pending"),
        _entry("r0002", "total"),
    ])
    stats = queue.stats()
    assert stats["total"] == 2
    assert stats["total"] == len(queue.list())


def test_stats_total_survives_total_status_with_missing_status(tmp_path):
    queue = _queue(tmp_path, "missing.json", [
        _entry("r0001", "total"),
        _entry("r0002"),
    ])
    stats = queue.stats()
    assert stats["total"] == 2
    assert stats["unknown"] == 1


def test_control_empty_store_stats(tmp_path):
    queue = _queue(tmp_path, "empty.json", [])
    assert queue.stats() == {"total": 0}


def test_control_normal_status_counts(tmp_path):
    queue = _queue(tmp_path, "normal.json", [
        _entry("r0001", "pending"),
        _entry("r0002", "pending"),
        _entry("r0003", "approved"),
        _entry("r0004", "rejected"),
    ])
    assert queue.stats() == {
        "total": 4, "pending": 2, "approved": 1, "rejected": 1}


def test_control_missing_status_counts_as_unknown(tmp_path):
    queue = _queue(tmp_path, "unknown.json", [
        _entry("r0001"),
        _entry("r0002", "pending"),
    ])
    stats = queue.stats()
    assert stats["total"] == 2
    assert stats["unknown"] == 1
    assert stats["pending"] == 1


def test_control_stats_reloads_external_changes(tmp_path):
    path = tmp_path / "reload.json"
    path.write_text(json.dumps([
        _entry("r0001", "pending"),
    ]), encoding="utf-8")
    queue = ResearchQueue(path)
    assert queue.stats() == {"total": 1, "pending": 1}
    path.write_text(json.dumps([
        _entry("r0001", "pending"),
        _entry("r0002", "approved"),
    ]), encoding="utf-8")
    stats = queue.stats()
    assert stats["total"] == 2
    assert stats["pending"] == 1
    assert stats["approved"] == 1


def test_control_store_lifecycle_stats(tmp_path):
    queue = ResearchQueue(tmp_path / "life.json")
    first = queue.add("Ankara")
    second = queue.add("Istanbul")
    assert queue.stats() == {"total": 2, "pending": 2}
    queue.approve(first["id"])
    assert queue.stats() == {"total": 2, "approved": 1, "pending": 1}
    queue.reject(second["id"])
    assert queue.stats() == {
        "total": 2, "approved": 1, "rejected": 1}


def test_control_other_statuses_visible(tmp_path):
    queue = _queue(tmp_path, "statuses.json", [
        _entry("r0001", "pending"),
        _entry("r0002", "running"),
        _entry("r0003", "error"),
        _entry("r0004", "done"),
    ])
    stats = queue.stats()
    assert stats["total"] == 4
    assert stats["pending"] == 1
    assert stats["running"] == 1
    assert stats["error"] == 1
    assert stats["done"] == 1


def test_control_duplicate_statuses_are_all_counted(tmp_path):
    queue = _queue(tmp_path, "dupes.json", [
        _entry("r0001", "pending"),
        _entry("r0002", "pending"),
        _entry("r0003", "pending"),
    ])
    assert queue.stats() == {"total": 3, "pending": 3}


def test_control_stats_does_not_mutate_items(tmp_path):
    path = tmp_path / "immutable.json"
    path.write_text(json.dumps([
        _entry("r0001", "pending"),
        _entry("r0002", "done"),
    ]), encoding="utf-8")
    queue = ResearchQueue(path)
    before = path.read_text(encoding="utf-8")
    assert queue.stats() == {"total": 2, "pending": 1, "done": 1}
    assert path.read_text(encoding="utf-8") == before
    assert queue.list() == [
        _entry("r0001", "pending"),
        _entry("r0002", "done"),
    ]
