"""Hidden tests for weekly_reports.WeeklyReportArchive.verify missing SHA-256.

Defect: verify() only compares the stored SHA-256 when ``stored_sha`` is
truthy (``if stored_sha and actual_sha != stored_sha``). A report index entry
whose ``sha256`` field is missing, null or empty therefore verifies as ``ok``
even though repair() treats a missing ``old_sha`` as metadata that needs
repairing. Verification must flag an absent stored hash as a hash mismatch.
"""
from __future__ import annotations

import hashlib
import json

from atomzero.weekly_reports import WeeklyReportArchive


def _record(tmp_path, name="report.md", text="# Report\n"):
    report = tmp_path / name
    report.write_text(text, encoding="utf-8")
    index = tmp_path / "weekly_reports.json"
    archive = WeeklyReportArchive(index)
    archive.record(report, {"generated": "2026-11-21 09:00"})
    return index, report


def _entries(index):
    data = json.loads(index.read_text(encoding="utf-8"))
    return data["reports"] if isinstance(data, dict) else data


def _write_entries(index, entries):
    index.write_text(json.dumps({"version": 1, "reports": entries}),
                     encoding="utf-8")


def _drop_sha(index, name=None):
    entries = _entries(index)
    for entry in entries:
        if name is None or entry.get("name") == name:
            entry.pop("sha256", None)
    _write_entries(index, entries)


def test_verify_flags_missing_sha256_field(tmp_path):
    index, report = _record(tmp_path)
    _drop_sha(index)
    result = WeeklyReportArchive(index).verify()
    assert result["ok"] is False
    assert result["summary"] == {
        "total": 1, "ok": 0, "failed": 1, "missing": 0,
        "size_mismatch": 0, "hash_mismatch": 1,
    }
    item = result["entries"][0]
    assert item["status"] == "failed"
    assert item["problems"] == ["hash_mismatch"]
    assert item["actual_sha256"] == hashlib.sha256(
        report.read_bytes()).hexdigest()


def test_verify_flags_empty_sha256(tmp_path):
    index, _ = _record(tmp_path)
    entries = _entries(index)
    entries[0]["sha256"] = ""
    _write_entries(index, entries)
    result = WeeklyReportArchive(index).verify()
    assert result["ok"] is False
    assert result["summary"]["failed"] == 1
    assert result["summary"]["hash_mismatch"] == 1
    assert result["entries"][0]["status"] == "failed"
    assert result["entries"][0]["problems"] == ["hash_mismatch"]


def test_verify_flags_null_sha256(tmp_path):
    index, _ = _record(tmp_path)
    entries = _entries(index)
    entries[0]["sha256"] = None
    _write_entries(index, entries)
    result = WeeklyReportArchive(index).verify()
    assert result["ok"] is False
    assert result["summary"]["failed"] == 1
    assert result["summary"]["hash_mismatch"] == 1
    assert result["entries"][0]["status"] == "failed"
    assert result["entries"][0]["problems"] == ["hash_mismatch"]


def test_verify_missing_sha_with_same_size_content_change(tmp_path):
    index, report = _record(tmp_path, text="# A\n")
    report.write_text("# B\n", encoding="utf-8")
    _drop_sha(index)
    result = WeeklyReportArchive(index).verify()
    assert result["ok"] is False
    assert result["summary"]["size_mismatch"] == 0
    assert result["summary"]["hash_mismatch"] == 1
    assert result["entries"][0]["status"] == "failed"
    assert result["entries"][0]["problems"] == ["hash_mismatch"]


def test_verify_missing_sha_mixed_with_valid_entry(tmp_path):
    index, _ = _record(tmp_path, name="good.md", text="# Good\n")
    report = tmp_path / "bad.md"
    report.write_text("# Bad\n", encoding="utf-8")
    archive = WeeklyReportArchive(index)
    archive.record(report, {"generated": "2026-11-21 09:00"})
    _drop_sha(index, name="bad.md")
    result = WeeklyReportArchive(index).verify()
    assert result["ok"] is False
    assert result["summary"] == {
        "total": 2, "ok": 1, "failed": 1, "missing": 0,
        "size_mismatch": 0, "hash_mismatch": 1,
    }
    by_name = {item["name"]: item for item in result["entries"]}
    assert by_name["good.md"]["status"] == "ok"
    assert by_name["bad.md"]["status"] == "failed"
    assert by_name["bad.md"]["problems"] == ["hash_mismatch"]


def test_control_valid_sha256_still_verifies_ok(tmp_path):
    index, _ = _record(tmp_path)
    result = WeeklyReportArchive(index).verify()
    assert result["ok"] is True
    assert result["summary"] == {
        "total": 1, "ok": 1, "failed": 0, "missing": 0,
        "size_mismatch": 0, "hash_mismatch": 0,
    }
    assert result["entries"][0]["status"] == "ok"
    assert result["entries"][0]["problems"] == []


def test_control_tampered_content_still_hash_mismatch(tmp_path):
    index, report = _record(tmp_path, text="# Good\n")
    report.write_text("# Tampered content\n", encoding="utf-8")
    result = WeeklyReportArchive(index).verify()
    assert result["ok"] is False
    assert result["summary"]["hash_mismatch"] == 1
    assert result["summary"]["size_mismatch"] == 1
    assert result["entries"][0]["status"] == "failed"


def test_control_missing_file_still_missing(tmp_path):
    index, report = _record(tmp_path)
    report.unlink()
    result = WeeklyReportArchive(index).verify()
    assert result["ok"] is False
    assert result["summary"]["missing"] == 1
    assert result["summary"]["failed"] == 1
    assert result["entries"][0]["status"] == "missing"
    assert result["entries"][0]["problems"] == ["missing"]


def test_control_size_mismatch_only_still_reported(tmp_path):
    index, report = _record(tmp_path, text="# A\n")
    report.write_text("# Longer\n", encoding="utf-8")
    entries = _entries(index)
    entries[0]["sha256"] = hashlib.sha256(report.read_bytes()).hexdigest()
    _write_entries(index, entries)
    result = WeeklyReportArchive(index).verify()
    assert result["ok"] is False
    assert result["summary"]["size_mismatch"] == 1
    assert result["summary"]["hash_mismatch"] == 0
    assert result["entries"][0]["status"] == "failed"
    assert result["entries"][0]["problems"] == ["size_mismatch"]


def test_control_repair_missing_sha_then_verify_ok(tmp_path):
    index, _ = _record(tmp_path)
    _drop_sha(index)
    archive = WeeklyReportArchive(index)
    repaired = archive.repair()
    assert repaired["summary"]["repaired"] == 1
    assert repaired["entries"][0]["status"] == "repaired"
    assert repaired["entries"][0]["old_sha256"] == ""
    verification = WeeklyReportArchive(index).verify()
    assert verification["ok"] is True
    assert verification["summary"]["ok"] == 1
