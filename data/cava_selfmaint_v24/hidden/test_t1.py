import copy
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.weekly_reports import WeeklyReportArchive


def _setup(tmp_path):
    report = tmp_path / "weekly.md"
    report.write_text("# Weekly review\nbody\n", encoding="utf-8")
    archive = WeeklyReportArchive(tmp_path / "reports.json")
    review = {
        "generated": "2026-11-22 09:00",
        "period_days": 7,
        "tag": "work",
        "task_counts": {"open": 1, "completed_recent": 2},
        "graph": {"entities": [{"name": "A"}], "connections": []},
    }
    archive.record(report, review, exported_at="2026-11-22T10:00:00")
    return report, archive


def test_list_item_nested_counts_isolated_from_archive(tmp_path):
    _report, archive = _setup(tmp_path)
    items = archive.list()
    assert items[0]["task_counts"]["open"] == 1
    items[0]["task_counts"]["open"] = 99
    assert archive.reports[0]["task_counts"]["open"] == 1


def test_list_handles_non_mapping_task_counts(tmp_path):
    report = tmp_path / "weekly.md"
    report.write_text("# Weekly\n", encoding="utf-8")
    index = tmp_path / "reports.json"
    data = report.read_bytes()
    entry = {
        "id": "w0001",
        "title": "Weekly review - 2026-11-22 09:00",
        "path": str(report.resolve()),
        "name": "weekly.md",
        "generated": "2026-11-22 09:00",
        "exported_at": "2026-11-22T10:00:00",
        "period_days": 7,
        "tag": "all",
        "task_counts": "not-a-mapping",
        "pending_gap_count": 0,
        "recent_source_count": 0,
        "entities": 0,
        "connections": 0,
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }
    index.write_text(json.dumps({"version": 1, "reports": [entry]}),
                     encoding="utf-8")
    archive = WeeklyReportArchive(index)
    items = archive.list()
    assert items[0]["task_counts"] == "not-a-mapping"
    assert items[0]["exists"] is True


def test_list_filters_order_limit_and_exists_unchanged(tmp_path):
    report_a, archive = _setup(tmp_path)
    report_b = tmp_path / "other.md"
    report_b.write_text("# Other\n", encoding="utf-8")
    archive.record(
        report_b,
        {"generated": "2026-11-21 09:00", "period_days": 7,
         "tag": "home", "task_counts": {"open": 2}},
        exported_at="2026-11-21T10:00:00")
    newest = archive.list()
    assert [item["id"] for item in newest] == ["w0001", "w0002"]
    oldest = archive.list(order="oldest")
    assert [item["id"] for item in oldest] == ["w0002", "w0001"]
    home = archive.list(tag="#home")
    assert [item["id"] for item in home] == ["w0002"]
    limited = archive.list(limit=1)
    assert len(limited) == 1 and limited[0]["id"] == "w0001"
    assert all(item["exists"] is True for item in archive.list())
    missing = WeeklyReportArchive(tmp_path / "empty.json").list()
    assert missing == []


def test_list_purity_index_and_archive_entries_unchanged(tmp_path):
    _report, archive = _setup(tmp_path)
    index = tmp_path / "reports.json"
    before_bytes = index.read_bytes()
    before_reports = copy.deepcopy(archive.reports)
    archive.list(query="weekly", tag="work", order="newest")
    assert index.read_bytes() == before_bytes
    assert archive.reports == before_reports
