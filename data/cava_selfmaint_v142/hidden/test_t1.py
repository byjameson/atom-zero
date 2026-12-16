import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.weekly_reports import WeeklyReportArchive, WeeklyReportError


def test_markdown_wraps_a_non_utf8_report(tmp_path):
    report = tmp_path / "report.md"
    report.write_bytes(b"\xff\xfe\x00hello")
    archive = WeeklyReportArchive(tmp_path / "index.json")
    entry = archive.record(report, {"generated": "2026-01-01"})
    with pytest.raises(WeeklyReportError):
        archive.markdown(entry["id"])


def test_markdown_reads_a_utf8_report(tmp_path):
    report = tmp_path / "report.md"
    report.write_text("hello", encoding="utf-8")
    archive = WeeklyReportArchive(tmp_path / "index.json")
    entry = archive.record(report, {"generated": "2026-01-01"})
    loaded, text = archive.markdown(entry["id"])
    assert loaded["id"] == entry["id"]
    assert text == "hello"
