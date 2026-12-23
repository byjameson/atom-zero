"""Hidden audit60 tests 2/4: WeeklyReportArchive._next_id oversized stored ids.

Target: atomzero/weekly_reports.py::WeeklyReportArchive._next_id(). Stored
report ids are matched with r"w(\\d+)" and converted with int() without
protection. A persisted index containing an id with more than Python's
integer-string digit limit (for example "w" followed by 5000 digits) makes
int() raise ValueError, so record() cannot assign an id for a new report path
and crashes instead of treating that stored id as unusable metadata.
Oversized numeric ids must be ignored when choosing the next id (like other
non-matching ids), while normal w<N> ids keep their existing 4-digit
formatting behavior.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import json

import pytest

from atomzero.weekly_reports import WeeklyReportArchive, WeeklyReportError


HUGE_ID = "w" + "9" * 5000
HUGE_ZERO_ID = "w" + "0" * 5000


def _report_file(path, text="# Weekly report\n"):
    path.write_text(text, encoding="utf-8")
    return path


def _index(tmp_path, reports, name="index.json"):
    path = tmp_path / name
    path.write_text(json.dumps({"version": 1, "reports": reports}),
                    encoding="utf-8")
    return path


def _entry(report_id, path):
    return {
        "id": report_id, "title": "Weekly review", "path": str(path),
        "name": path.name, "generated": "2026-11-22 09:00",
        "exported_at": "2026-11-22T09:00:00", "period_days": 7,
        "tag": "all", "task_counts": {}, "pending_gap_count": 0,
        "recent_source_count": 0, "entities": 0, "connections": 0,
        "size_bytes": 16, "sha256": "a" * 64,
    }


def _review():
    return {"generated": "2026-11-23 09:00", "period_days": 7,
            "task_counts": {}, "graph": {}, "pending_gap_count": 0,
            "recent_source_count": 0, "tag": "all"}


# ---------------------------------------------------------------- defects

def test_defect_record_new_path_after_oversized_index_id(tmp_path):
    old_report = _report_file(tmp_path / "old.md")
    index = _index(tmp_path, [_entry(HUGE_ID, old_report)])
    new_report = _report_file(tmp_path / "new.md")
    archive = WeeklyReportArchive(index)
    entry = archive.record(new_report, _review())
    assert entry["id"] == "w0001"
    assert entry["path"] == str(new_report.resolve())
    stored = json.loads(index.read_text(encoding="utf-8"))["reports"]
    assert {item["id"] for item in stored} == {HUGE_ID, "w0001"}


def test_defect_next_id_static_ignores_oversized_id():
    assert WeeklyReportArchive._next_id([{"id": HUGE_ID}]) == "w0001"


def test_defect_oversized_with_valid_ids_uses_highest_valid(tmp_path):
    old_report = _report_file(tmp_path / "old.md")
    index = _index(tmp_path, [
        _entry(HUGE_ID, tmp_path / "huge.md"),
        _entry("w0002", tmp_path / "two.md"),
        _entry("w0009", tmp_path / "nine.md"),
        _entry("name", tmp_path / "name.md"),
        _entry(None, tmp_path / "none.md"),
        _entry(5, tmp_path / "five.md"),
        _entry("W0020", tmp_path / "upper.md"),
    ])
    new_report = _report_file(tmp_path / "new.md")
    archive = WeeklyReportArchive(index)
    entry = archive.record(new_report, _review())
    assert entry["id"] == "w0010"
    assert "w0010" in {item["id"] for item in WeeklyReportArchive(
        index).list(limit=50)}


def test_defect_leading_zero_oversized_id_is_skipped():
    assert WeeklyReportArchive._next_id([
        {"id": HUGE_ZERO_ID}, {"id": "w0004"}]) == "w0005"


def test_defect_multiple_oversized_ids_are_skipped():
    reports = [
        {"id": "w" + "1" * 4500},
        {"id": "w" + "8" * 6000},
        {"id": "w0012"},
    ]
    assert WeeklyReportArchive._next_id(reports) == "w0013"


def test_defect_record_counts_only_valid_ids_with_oversized_present(tmp_path):
    old_report = _report_file(tmp_path / "old.md")
    index = _index(tmp_path, [
        _entry(HUGE_ID, old_report),
        _entry("w0007", tmp_path / "seven.md"),
    ])
    new_report = _report_file(tmp_path / "new.md")
    archive = WeeklyReportArchive(index)
    entry = archive.record(new_report, _review())
    assert entry["id"] == "w0008"
    ids = [item["id"] for item in json.loads(
        index.read_text(encoding="utf-8"))["reports"]]
    assert HUGE_ID in ids
    assert "w0008" in ids


def test_defect_next_id_callable_after_record_with_oversized_entry(tmp_path):
    old_report = _report_file(tmp_path / "old.md")
    index = _index(tmp_path, [_entry(HUGE_ID, old_report)])
    archive = WeeklyReportArchive(index)
    archive.record(_report_file(tmp_path / "a.md"), _review())
    assert WeeklyReportArchive._next_id(archive.reports) == "w0002"


def test_defect_missing_report_error_before_id_allocation(tmp_path):
    # The file check still happens before id allocation; a missing file must
    # keep raising WeeklyReportError even when the index has oversized ids.
    index = _index(tmp_path, [_entry(HUGE_ID, tmp_path / "old.md")])
    archive = WeeklyReportArchive(index)
    with pytest.raises(WeeklyReportError, match="not found"):
        archive.record(tmp_path / "missing.md", _review())


# ---------------------------------------------------------------- controls

def test_control_empty_and_valid_ids_unchanged():
    assert WeeklyReportArchive._next_id([]) == "w0001"
    assert WeeklyReportArchive._next_id([
        {"id": "w0003"}, {"id": "w0009"}, {"id": "w0001"}]) == "w0010"


def test_control_nonmatching_ids_are_ignored():
    reports = [
        {"id": None}, {"id": 5}, {"id": "x0009"}, {"id": "W0009"},
        {"id": "w"}, {"id": "w-1"}, {"id": ""}, {"id": "w 4"},
    ]
    assert WeeklyReportArchive._next_id(reports) == "w0001"


def test_control_five_digit_id_formatting_unchanged():
    assert WeeklyReportArchive._next_id([{"id": "w12345"}]) == "w12346"


def test_control_record_normal_sequence_and_update(tmp_path):
    index = tmp_path / "index.json"
    report = _report_file(tmp_path / "report.md")
    first = WeeklyReportArchive(index).record(report, _review())
    second = WeeklyReportArchive(index).record(
        _report_file(tmp_path / "second.md"), _review())
    updated = WeeklyReportArchive(index).record(
        report, dict(_review(), period_days=30))
    assert first["id"] == "w0001"
    assert second["id"] == "w0002"
    assert updated["id"] == "w0001"
    assert updated["period_days"] == 30
    assert len(WeeklyReportArchive(index).list(limit=50)) == 2
