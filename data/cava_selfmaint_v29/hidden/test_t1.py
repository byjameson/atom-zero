import copy
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.weekly_reports import WeeklyReportArchive


def _archive(tmp_path):
    report = tmp_path / "weekly.md"
    report.write_text("# Weekly\n", encoding="utf-8")
    archive = WeeklyReportArchive(tmp_path / "reports.json")
    report_id = archive.record(
        report,
        {"generated": "2026-11-22 09:00", "period_days": 7,
         "task_counts": {"open": 1, "nested": {"items": [1]}},
         "graph": {"entities": [], "connections": []}},
        exported_at="2026-11-22T10:00:00")["id"]
    return report, archive, report_id


def test_verify_entry_nested_values_isolated(tmp_path):
    _report, archive, report_id = _archive(tmp_path)
    result = archive.verify()
    entry = next(item for item in result["entries"]
                 if item["id"] == report_id)
    entry["task_counts"]["open"] = 99
    entry["task_counts"]["nested"]["items"].append(99)
    stored = next(item for item in archive.reports
                  if item["id"] == report_id)
    assert stored["task_counts"]["open"] == 1
    assert stored["task_counts"]["nested"]["items"] == [1]


def test_verify_non_mapping_task_counts_preserved(tmp_path):
    report = tmp_path / "weekly.md"
    report.write_text("# Weekly\n", encoding="utf-8")
    data = report.read_bytes()
    index = tmp_path / "reports.json"
    index.write_text(json.dumps({"version": 1, "reports": [{
        "id": "w0001",
        "title": "Weekly",
        "path": str(report.resolve()),
        "name": report.name,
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
    }]}), encoding="utf-8")
    archive = WeeklyReportArchive(index)
    result = archive.verify()
    assert result["entries"][0]["task_counts"] == "not-a-mapping"


def test_verify_summary_and_status_unchanged(tmp_path):
    _report, archive, report_id = _archive(tmp_path)
    result = archive.verify()
    assert result["summary"]["total"] == 1
    assert result["summary"]["ok"] == 1
    assert result["entries"][0]["status"] == "ok"
    assert result["entries"][0]["problems"] == []
    assert result["entries"][0]["actual_sha256"]


def test_verify_purity_archive_and_index_unchanged(tmp_path):
    _report, archive, report_id = _archive(tmp_path)
    index = tmp_path / "reports.json"
    before_bytes = index.read_bytes()
    before_reports = copy.deepcopy(archive.reports)
    archive.verify()
    assert index.read_bytes() == before_bytes
    assert archive.reports == before_reports
