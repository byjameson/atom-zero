import copy
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.weekly_reports import WeeklyReportArchive


def _archive_with_missing(tmp_path):
    archive = WeeklyReportArchive(tmp_path / "reports.json")
    report = tmp_path / "weekly.md"
    report.write_text("# Weekly\n", encoding="utf-8")
    archive.record(report, {"generated": "2026-12-01 09:00"})
    report.unlink()
    return archive


def test_prune_save_failure_rolls_back(tmp_path, monkeypatch):
    archive = _archive_with_missing(tmp_path)
    before = copy.deepcopy(archive.reports)

    def boom():
        raise OSError("disk full")

    monkeypatch.setattr(archive, "_save", boom)
    with pytest.raises(OSError):
        archive.prune()
    assert archive.reports == before
    archive._reload()
    assert archive.reports == before


def test_prune_success_removes_missing_and_persists(tmp_path):
    archive = _archive_with_missing(tmp_path)
    assert archive.prune() == 1
    assert archive.list() == []
    reloaded = WeeklyReportArchive(archive.path)
    assert reloaded.list() == []
    assert archive.prune() == 0
