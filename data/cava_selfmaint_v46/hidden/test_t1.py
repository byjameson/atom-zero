import copy
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.weekly_reports import WeeklyReportArchive, WeeklyReportError


def _archive(tmp_path):
    report = tmp_path / "weekly.md"
    report.write_text("# Weekly\n", encoding="utf-8")
    return WeeklyReportArchive(tmp_path / "reports.json"), report


REVIEW = {"generated": "2026-12-01 09:00", "task_counts": {"open": 1}}


def test_save_failure_rolls_back(tmp_path, monkeypatch):
    archive, report = _archive(tmp_path)
    before = copy.deepcopy(archive.reports)

    def boom():
        raise OSError("disk full")

    monkeypatch.setattr(archive, "_save", boom)
    with pytest.raises(OSError):
        archive.record(report, dict(REVIEW))
    assert archive.reports == before


def test_success_and_id_reuse(tmp_path):
    archive, report = _archive(tmp_path)
    created = archive.record(report, dict(REVIEW),
                             exported_at="2026-12-01T10:00:00")
    fresh = WeeklyReportArchive(archive.path)
    assert [item["id"] for item in fresh.reports] == [created["id"]]
    again = archive.record(report, dict(REVIEW),
                           exported_at="2026-12-02T10:00:00")
    assert again["id"] == created["id"]
    assert len(archive.reports) == 1


def test_missing_file_unchanged(tmp_path):
    archive, _ = _archive(tmp_path)
    with pytest.raises(WeeklyReportError):
        archive.record(tmp_path / "missing.md", {"task_counts": {}})
    assert archive.reports == []
