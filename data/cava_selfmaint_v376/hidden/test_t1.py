"""Hidden tests for WeeklyReportArchive.compare non-finite metric handling.

Defect: compare() converts persisted report metrics with int(...) inside a
local helper whose except tuple is (TypeError, ValueError). A valid JSON number
such as 1e400 (or -1e400) parses as float("inf") / float("-inf"); int(...)
raises OverflowError, escaping compare() instead of falling back to 0 like
other malformed metric values.
"""
from __future__ import annotations

import json

import pytest

from atomzero.weekly_reports import WeeklyReportArchive, WeeklyReportError


def _entry(report_id, task_counts=None, **overrides):
    entry = {
        "id": report_id,
        "title": f"Report {report_id}",
        "path": "",
        "name": f"{report_id}.md",
        "generated": "2026-11-21 09:00",
        "exported_at": "2026-11-21T09:00:00Z",
        "period_days": 7,
        "tag": "all",
        "task_counts": task_counts or {
            "open": 1, "completed_recent": 1, "completed_total": 2},
        "pending_gap_count": 0,
        "recent_source_count": 0,
        "entities": 0,
        "connections": 0,
        "size_bytes": 0,
        "sha256": "a" * 64,
    }
    entry.update(overrides)
    return entry


def _seed(path, left, right):
    payload = {"version": 1, "reports": [left, right]}
    text = json.dumps(payload, indent=2)
    text = text.replace('"__INF__"', "1e400")
    text = text.replace('"__NEG_INF__"', "-1e400")
    path.write_text(text, encoding="utf-8")
    return WeeklyReportArchive(path)


def _metrics(comparison):
    return {item["key"]: item for item in comparison["metrics"]}


def test_compare_handles_positive_inf_task_count(tmp_path):
    archive = _seed(
        tmp_path / "index.json",
        _entry("w0001", {"open": "__INF__", "completed_recent": 0,
                         "completed_total": 0}),
        _entry("w0002", {"open": 5, "completed_recent": 0,
                         "completed_total": 0}),
    )
    metrics = _metrics(archive.compare("w0001", "w0002"))
    assert metrics["open"]["left"] == 0
    assert metrics["open"]["right"] == 5
    assert metrics["open"]["delta"] == 5


def test_compare_handles_negative_inf_task_count(tmp_path):
    archive = _seed(
        tmp_path / "index.json",
        _entry("w0001", {"open": 1, "completed_recent": 0,
                         "completed_total": "__NEG_INF__"}),
        _entry("w0002", {"open": 1, "completed_recent": 0,
                         "completed_total": 4}),
    )
    metrics = _metrics(archive.compare("w0001", "w0002"))
    assert metrics["completed_total"]["left"] == 0
    assert metrics["completed_total"]["right"] == 4
    assert metrics["completed_total"]["delta"] == 4


def test_compare_handles_positive_inf_top_level_metric(tmp_path):
    archive = _seed(
        tmp_path / "index.json",
        _entry("w0001", pending_gap_count="__INF__"),
        _entry("w0002", pending_gap_count=3),
    )
    metrics = _metrics(archive.compare("w0001", "w0002"))
    assert metrics["pending_gap_count"]["left"] == 0
    assert metrics["pending_gap_count"]["right"] == 3
    assert metrics["pending_gap_count"]["delta"] == 3


def test_compare_handles_inf_metric_on_right_side(tmp_path):
    archive = _seed(
        tmp_path / "index.json",
        _entry("w0001", {"open": 2, "completed_recent": 0,
                         "completed_total": 0}),
        _entry("w0002", {"open": "__INF__", "completed_recent": 0,
                         "completed_total": 0}),
    )
    metrics = _metrics(archive.compare("w0001", "w0002"))
    assert metrics["open"]["left"] == 2
    assert metrics["open"]["right"] == 0
    assert metrics["open"]["delta"] == -2


def test_compare_handles_inf_size_and_period_metrics(tmp_path):
    archive = _seed(
        tmp_path / "index.json",
        _entry("w0001", size_bytes="__INF__", period_days=7),
        _entry("w0002", size_bytes=12, period_days=14),
    )
    metrics = _metrics(archive.compare("w0001", "w0002"))
    assert metrics["size_bytes"]["left"] == 0
    assert metrics["size_bytes"]["right"] == 12
    assert metrics["size_bytes"]["delta"] == 12
    assert metrics["period_days"]["left"] == 7
    assert metrics["period_days"]["right"] == 14
    assert metrics["period_days"]["delta"] == 7


def test_control_malformed_non_finite_values_fall_back(tmp_path):
    archive = _seed(
        tmp_path / "index.json",
        _entry("w0001", {"open": "not-a-number",
                         "completed_recent": None,
                         "completed_total": 0},
               pending_gap_count="bad", recent_source_count=None),
        _entry("w0002", {"open": 3, "completed_recent": 1,
                         "completed_total": 2},
               pending_gap_count=4, recent_source_count=2),
    )
    metrics = _metrics(archive.compare("w0001", "w0002"))
    assert metrics["open"]["left"] == 0
    assert metrics["open"]["right"] == 3
    assert metrics["completed_recent"]["left"] == 0
    assert metrics["pending_gap_count"]["left"] == 0
    assert metrics["pending_gap_count"]["right"] == 4
    assert metrics["recent_source_count"]["left"] == 0


def test_control_valid_compare_metrics_and_hashes_unchanged(tmp_path):
    archive = _seed(
        tmp_path / "index.json",
        _entry("w0001", {"open": 1, "completed_recent": 0,
                         "completed_total": 1},
               pending_gap_count=0, recent_source_count=1,
               size_bytes=10, period_days=7, sha256="a" * 64),
        _entry("w0002", {"open": 3, "completed_recent": 2,
                         "completed_total": 4},
               pending_gap_count=2, recent_source_count=3,
               size_bytes=20, period_days=14, sha256="b" * 64),
    )
    comparison = archive.compare("w0001", "w0002")
    metrics = _metrics(comparison)
    assert metrics["open"]["delta"] == 2
    assert metrics["completed_recent"]["delta"] == 2
    assert metrics["completed_total"]["delta"] == 3
    assert metrics["size_bytes"]["delta"] == 10
    assert metrics["period_days"]["delta"] == 7
    assert comparison["same_report"] is False
    assert comparison["hash_equal"] is False
    same = archive.compare("w0001", "w0001")
    assert same["same_report"] is True
    assert same["hash_equal"] is True
    assert all(item["delta"] == 0 for item in same["metrics"])


def test_control_missing_report_still_raises(tmp_path):
    archive = _seed(
        tmp_path / "index.json",
        _entry("w0001"),
        _entry("w0002"),
    )
    with pytest.raises(WeeklyReportError):
        archive.compare("w0001", "w9999")
