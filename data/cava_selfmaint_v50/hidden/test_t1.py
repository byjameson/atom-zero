import copy
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.weekly_reports import WeeklyReportArchive


def _archive(tmp_path):
    archive = WeeklyReportArchive(tmp_path / "reports.json")
    for index in range(2):
        report = tmp_path / f"weekly{index}.md"
        report.write_text("# Weekly\n", encoding="utf-8")
        archive.record(
            report, {"generated": f"2026-12-0{index + 1} 09:00"},
            exported_at=f"2026-12-0{index + 1}T10:00:00")
    return archive


def test_keep_failure(tmp_path, monkeypatch):
    archive = _archive(tmp_path)
    before = copy.deepcopy(archive.reports)

    def boom():
        raise OSError("disk full")

    monkeypatch.setattr(archive, "_save", boom)
    with pytest.raises(OSError):
        archive.keep(1)
    assert archive.reports == before
    archive._reload()
    assert archive.reports == before


def test_keep_success_removes_older_entries(tmp_path):
    archive = _archive(tmp_path)
    assert archive.keep(1) == 1
    assert len(archive.reports) == 1
    fresh = WeeklyReportArchive(archive.path)
    assert len(fresh.reports) == 1
