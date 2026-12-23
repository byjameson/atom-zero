"""Hidden tests for WeeklyReportArchive.repair non-finite size_bytes overflow.

Defect: repair() converts the stored size with
``old_size = int(entry.get("size_bytes"))`` inside try/except
(TypeError, ValueError). A persisted JSON index entry with the valid JSON
number 1e400 (or -1e400) is loaded by Python's json as float('inf') /
float('-inf'); int() raises OverflowError, which escapes repair() instead of
being treated as absent old metadata and repairing the entry, unlike other
non-integer stored sizes and the sibling non-finite metric handling.
"""
from __future__ import annotations

import hashlib
import json

from atomzero.weekly_reports import WeeklyReportArchive


def _record(tmp_path, name="report.md", text="# Report\n"):
    report = tmp_path / name
    report.write_text(text, encoding="utf-8")
    index = tmp_path / "weekly_reports.json"
    WeeklyReportArchive(index).record(
        report, {"generated": "2026-11-21 09:00"})
    return index, report


def _set_size(index, token, name=None):
    data = json.loads(index.read_text(encoding="utf-8"))
    entries = data["reports"] if isinstance(data, dict) else data
    for entry in entries:
        if name is None or entry.get("name") == name:
            entry["size_bytes"] = "__SIZE__"
    text = json.dumps({"version": 1, "reports": entries}).replace(
        '"__SIZE__"', token)
    index.write_text(text, encoding="utf-8")


def test_repair_positive_infinity_size_does_not_raise(tmp_path):
    index, report = _record(tmp_path)
    _set_size(index, "1e400")
    result = WeeklyReportArchive(index).repair()
    item = result["entries"][0]
    data = report.read_bytes()
    assert result["ok"] is True
    assert result["summary"]["repaired"] == 1
    assert item["status"] == "repaired"
    assert item["old_size_bytes"] is None
    assert item["actual_size_bytes"] == len(data)
    assert item["actual_sha256"] == hashlib.sha256(data).hexdigest()


def test_repair_negative_infinity_size_does_not_raise(tmp_path):
    index, report = _record(tmp_path)
    _set_size(index, "-1e400")
    result = WeeklyReportArchive(index).repair()
    item = result["entries"][0]
    assert item["status"] == "repaired"
    assert item["old_size_bytes"] is None
    assert item["actual_size_bytes"] == report.stat().st_size
    assert result["summary"]["repaired"] == 1


def test_repair_positive_infinity_persists_corrected_metadata(tmp_path):
    index, report = _record(tmp_path)
    _set_size(index, "1e400")
    WeeklyReportArchive(index).repair()
    data = json.loads(index.read_text(encoding="utf-8"))
    entry = data["reports"][0]
    raw = report.read_bytes()
    assert entry["size_bytes"] == len(raw)
    assert entry["sha256"] == hashlib.sha256(raw).hexdigest()
    assert entry.get("metadata_repaired_at")
    verification = WeeklyReportArchive(index).verify()
    assert verification["ok"] is True
    assert verification["entries"][0]["status"] == "ok"


def test_repair_negative_infinity_persists_corrected_metadata(tmp_path):
    index, report = _record(tmp_path)
    _set_size(index, "-1e400")
    WeeklyReportArchive(index).repair()
    data = json.loads(index.read_text(encoding="utf-8"))
    entry = data["reports"][0]
    raw = report.read_bytes()
    assert entry["size_bytes"] == len(raw)
    assert entry["sha256"] == hashlib.sha256(raw).hexdigest()
    assert entry.get("metadata_repaired_at")


def test_repair_infinity_size_with_missing_file_reports_missing(tmp_path):
    index, report = _record(tmp_path)
    _set_size(index, "1e400")
    report.unlink()
    result = WeeklyReportArchive(index).repair()
    item = result["entries"][0]
    assert result["ok"] is False
    assert result["summary"]["missing"] == 1
    assert item["status"] == "missing"
    assert item["old_size_bytes"] is None
    assert item["actual_size_bytes"] is None


def test_repair_report_id_filter_handles_infinity_size(tmp_path):
    index, first = _record(tmp_path, name="first.md", text="# First\n")
    second = tmp_path / "second.md"
    second.write_text("# Second\n", encoding="utf-8")
    archive = WeeklyReportArchive(index)
    archive.record(second, {"generated": "2026-11-21 09:00"})
    _set_size(index, "1e400", name="second.md")
    result = WeeklyReportArchive(index).repair(report_id="w0002")
    assert result["summary"]["total"] == 1
    assert result["summary"]["repaired"] == 1
    item = result["entries"][0]
    assert item["id"] == "w0002"
    assert item["old_size_bytes"] is None
    assert item["status"] == "repaired"


def test_control_finite_wrong_size_is_repaired(tmp_path):
    index, report = _record(tmp_path)
    _set_size(index, "0")
    result = WeeklyReportArchive(index).repair()
    item = result["entries"][0]
    assert item["status"] == "repaired"
    assert item["old_size_bytes"] == 0
    assert item["actual_size_bytes"] == report.stat().st_size


def test_control_null_size_is_repaired(tmp_path):
    index, report = _record(tmp_path)
    data = json.loads(index.read_text(encoding="utf-8"))
    data["reports"][0]["size_bytes"] = None
    index.write_text(json.dumps(data), encoding="utf-8")
    result = WeeklyReportArchive(index).repair()
    item = result["entries"][0]
    assert item["status"] == "repaired"
    assert item["old_size_bytes"] is None
    assert item["actual_size_bytes"] == report.stat().st_size


def test_control_string_size_is_repaired(tmp_path):
    index, report = _record(tmp_path)
    _set_size(index, '"not-a-number"')
    result = WeeklyReportArchive(index).repair()
    item = result["entries"][0]
    assert item["status"] == "repaired"
    assert item["old_size_bytes"] is None
    assert item["actual_size_bytes"] == report.stat().st_size


def test_control_valid_metadata_remains_ok(tmp_path):
    index, report = _record(tmp_path)
    result = WeeklyReportArchive(index).repair()
    item = result["entries"][0]
    assert result["ok"] is True
    assert result["summary"]["ok"] == 1
    assert result["summary"]["repaired"] == 0
    assert item["status"] == "ok"
    assert item["old_size_bytes"] == report.stat().st_size
