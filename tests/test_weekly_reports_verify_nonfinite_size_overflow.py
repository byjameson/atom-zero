"""Hidden audit68 tests: WeeklyReportArchive.verify non-finite size overflow.

Target: atomzero/weekly_reports.py::WeeklyReportArchive.verify(). It parses
stored size_bytes with int(stored_size) inside try/except (TypeError,
ValueError). A persisted JSON number 1e400 / -1e400 is loaded by Python's json
as float('inf') / float('-inf'); int() raises OverflowError, which escapes
verify() instead of being treated as an invalid stored size and reported as a
size mismatch. Non-finite stored sizes must record a mismatch without raising;
valid metadata and existing missing/hash checks stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from atomzero.weekly_reports import WeeklyReportArchive


def _record(tmp_path, name="report.md", text="# Report\n"):
    report = tmp_path / name
    report.write_text(text, encoding="utf-8")
    index = tmp_path / "weekly_reports.json"
    WeeklyReportArchive(index).record(report, {"generated": "2026-11-21 09:00"})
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


# ---------------------------------------------------------------- defects

def test_defect_verify_positive_infinity_size_does_not_raise(tmp_path):
    index, report = _record(tmp_path)
    _set_size(index, "1e400")
    result = WeeklyReportArchive(index).verify()
    item = result["entries"][0]
    assert result["ok"] is False
    assert result["summary"]["total"] == 1
    assert result["summary"]["failed"] == 1
    assert result["summary"]["size_mismatch"] == 1
    assert result["summary"]["hash_mismatch"] == 0
    assert item["status"] == "failed"
    assert item["problems"] == ["size_mismatch"]
    assert item["actual_size_bytes"] == report.stat().st_size


def test_defect_verify_negative_infinity_size_does_not_raise(tmp_path):
    index, report = _record(tmp_path)
    _set_size(index, "-1e400")
    result = WeeklyReportArchive(index).verify()
    item = result["entries"][0]
    assert result["ok"] is False
    assert item["status"] == "failed"
    assert item["problems"] == ["size_mismatch"]
    assert item["actual_size_bytes"] == report.stat().st_size
    assert result["summary"]["size_mismatch"] == 1


def test_defect_verify_infinity_size_counts_with_valid_entry(tmp_path):
    index, first = _record(tmp_path, name="first.md", text="# First\n")
    second = tmp_path / "second.md"
    second.write_text("# Second\n", encoding="utf-8")
    archive = WeeklyReportArchive(index)
    archive.record(second, {"generated": "2026-11-22 09:00"})
    _set_size(index, "1e400", name="second.md")
    result = WeeklyReportArchive(index).verify()
    assert result["summary"]["total"] == 2
    assert result["summary"]["ok"] == 1
    assert result["summary"]["failed"] == 1
    assert result["summary"]["size_mismatch"] == 1
    statuses = {Path(entry["path"]).name: entry["status"]
                for entry in result["entries"]}
    assert statuses == {"first.md": "ok", "second.md": "failed"}


def test_defect_verify_infinity_size_missing_file_reports_missing(tmp_path):
    index, report = _record(tmp_path)
    _set_size(index, "1e400")
    report.unlink()
    result = WeeklyReportArchive(index).verify()
    item = result["entries"][0]
    assert item["status"] == "missing"
    assert item["problems"] == ["missing"]
    assert result["summary"]["missing"] == 1
    assert result["ok"] is False


# ---------------------------------------------------------------- controls

def test_control_verify_valid_entry_ok(tmp_path):
    index, report = _record(tmp_path)
    result = WeeklyReportArchive(index).verify()
    item = result["entries"][0]
    raw = report.read_bytes()
    assert result["ok"] is True
    assert item["status"] == "ok"
    assert item["problems"] == []
    assert item["actual_size_bytes"] == len(raw)
    assert item["actual_sha256"] == hashlib.sha256(raw).hexdigest()


def test_control_verify_finite_wrong_size_is_size_mismatch(tmp_path):
    index, _ = _record(tmp_path)
    _set_size(index, "999999")
    result = WeeklyReportArchive(index).verify()
    item = result["entries"][0]
    assert item["status"] == "failed"
    assert item["problems"] == ["size_mismatch"]
    assert result["summary"]["size_mismatch"] == 1


def test_control_verify_wrong_hash_is_hash_mismatch(tmp_path):
    index, _ = _record(tmp_path)
    data = json.loads(index.read_text(encoding="utf-8"))
    data["reports"][0]["sha256"] = "0" * 64
    index.write_text(json.dumps(data), encoding="utf-8")
    result = WeeklyReportArchive(index).verify()
    item = result["entries"][0]
    assert item["status"] == "failed"
    assert item["problems"] == ["hash_mismatch"]
    assert result["summary"]["hash_mismatch"] == 1


def test_control_verify_non_integer_string_size_already_fails_closed(tmp_path):
    index, _ = _record(tmp_path)
    _set_size(index, '"not-a-number"')
    result = WeeklyReportArchive(index).verify()
    item = result["entries"][0]
    assert item["status"] == "failed"
    assert item["problems"] == ["size_mismatch"]


def test_defect_verify_both_infinities_in_one_index(tmp_path):
    index, first = _record(tmp_path, name="first.md", text="# First\n")
    second = tmp_path / "second.md"
    second.write_text("# Second\n", encoding="utf-8")
    WeeklyReportArchive(index).record(second, {"generated": "2026-11-22 09:00"})
    _set_size(index, "1e400", name="first.md")
    _set_size(index, "-1e400", name="second.md")
    result = WeeklyReportArchive(index).verify()
    assert result["summary"]["total"] == 2
    assert result["summary"]["failed"] == 2
    assert result["summary"]["size_mismatch"] == 2
    assert {entry["status"] for entry in result["entries"]} == {"failed"}


def test_control_verify_empty_index_ok(tmp_path):
    index = tmp_path / "weekly_reports.json"
    result = WeeklyReportArchive(index).verify()
    assert result["ok"] is True
    assert result["summary"]["total"] == 0
    assert result["entries"] == []
