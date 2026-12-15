import copy
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.weekly_reports import WeeklyReportArchive, WeeklyReportError


def _archive(tmp_path):
    archive = WeeklyReportArchive(tmp_path / "reports.json")
    report = tmp_path / "weekly.md"
    report.write_text("# Weekly\n", encoding="utf-8")
    entry = archive.record(report, {"generated": "2026-12-01 09:00"})
    return archive, entry["id"]


def test_delete_with_save_failure(tmp_path, monkeypatch):
    archive, report_id = _archive(tmp_path)
    before = copy.deepcopy(archive.reports)

    def boom():
        raise OSError("disk full")

    monkeypatch.setattr(archive, "_save", boom)
    with pytest.raises(OSError):
        archive.delete(report_id)
    assert archive.reports == before
    archive._reload()
    assert archive.reports == before


def test_delete_success_removes_entry(tmp_path):
    archive, report_id = _archive(tmp_path)
    deleted = archive.delete(report_id)
    assert deleted["id"] == report_id
    assert archive.reports == []
    fresh = WeeklyReportArchive(archive.path)
    assert fresh.reports == []


def test_delete_missing_raises(tmp_path):
    archive, _ = _archive(tmp_path)
    with pytest.raises(WeeklyReportError):
        archive.delete("nope")
