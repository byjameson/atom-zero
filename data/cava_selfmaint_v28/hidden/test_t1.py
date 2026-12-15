import copy
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.weekly_reports import WeeklyReportArchive


def _archive(tmp_path):
    archive = WeeklyReportArchive(tmp_path / "reports.json")
    report1 = tmp_path / "one.md"
    report1.write_text("# One\n", encoding="utf-8")
    report2 = tmp_path / "two.md"
    report2.write_text("# Two\n", encoding="utf-8")
    id1 = archive.record(
        report1,
        {"generated": "2026-11-22 09:00", "period_days": 7,
         "task_counts": {"open": 1, "nested": {"items": [1]}},
         "graph": {"entities": [], "connections": []}},
        exported_at="2026-11-22T10:00:00")["id"]
    id2 = archive.record(
        report2,
        {"generated": "2026-11-21 09:00", "period_days": 7,
         "task_counts": {"open": 2, "nested": {"items": [2]}},
         "graph": {"entities": [], "connections": []}},
        exported_at="2026-11-21T10:00:00")["id"]
    return archive, id1, id2


def test_compare_left_nested_values_isolated(tmp_path):
    archive, id1, id2 = _archive(tmp_path)
    comparison = archive.compare(id1, id2)
    comparison["left"]["task_counts"]["open"] = 99
    comparison["left"]["task_counts"]["nested"]["items"].append(99)
    stored = next(item for item in archive.reports if item["id"] == id1)
    assert stored["task_counts"]["open"] == 1
    assert stored["task_counts"]["nested"]["items"] == [1]


def test_compare_right_nested_values_isolated(tmp_path):
    archive, id1, id2 = _archive(tmp_path)
    comparison = archive.compare(id1, id2)
    comparison["right"]["task_counts"]["open"] = 99
    comparison["right"]["task_counts"]["nested"]["items"].append(99)
    stored = next(item for item in archive.reports if item["id"] == id2)
    assert stored["task_counts"]["open"] == 2
    assert stored["task_counts"]["nested"]["items"] == [2]


def test_compare_non_mapping_task_counts_unchanged(tmp_path):
    report = tmp_path / "one.md"
    report.write_text("# One\n", encoding="utf-8")
    data = report.read_bytes()
    index = tmp_path / "reports.json"
    entries = []
    for rid in ("w0001", "w0002"):
        entries.append({
            "id": rid,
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
        })
    index.write_text(json.dumps({"version": 1, "reports": entries}),
                     encoding="utf-8")
    archive = WeeklyReportArchive(index)
    comparison = archive.compare("w0001", "w0002")
    assert comparison["left"]["task_counts"] == "not-a-mapping"
    assert comparison["right"]["task_counts"] == "not-a-mapping"


def test_compare_metrics_and_purity_unchanged(tmp_path):
    archive, id1, id2 = _archive(tmp_path)
    before = copy.deepcopy(archive.reports)
    comparison = archive.compare(id1, id2)
    assert comparison["left"]["id"] == id1
    assert comparison["right"]["id"] == id2
    assert comparison["metrics"]
    assert comparison["hash_equal"] is False
    assert archive.reports == before
