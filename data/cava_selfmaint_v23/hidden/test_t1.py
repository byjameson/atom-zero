import copy
import hashlib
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
        "graph": {"entities": [{"name": "A"}, {"name": "B"}],
                  "connections": [{"source": "A", "target": "B"}]},
    }
    return report, archive, review


def test_returned_entry_isolated_from_review_mutation(tmp_path):
    report, archive, review = _setup(tmp_path)
    entry = archive.record(
        report, review, exported_at="2026-11-22T10:00:00")
    review["task_counts"]["open"] = 99
    assert entry["task_counts"]["open"] == 1
    assert entry["task_counts"]["completed_recent"] == 2


def test_archive_entry_isolated_from_review_mutation(tmp_path):
    report, archive, review = _setup(tmp_path)
    archive.record(report, review, exported_at="2026-11-22T10:00:00")
    review["task_counts"]["open"] = 99
    assert archive.reports[0]["task_counts"]["open"] == 1


def test_record_purity_and_metadata(tmp_path):
    report, archive, review = _setup(tmp_path)
    before = copy.deepcopy(review)
    entry = archive.record(
        report, review, exported_at="2026-11-22T10:00:00")
    assert review == before
    assert entry["id"] == "w0001"
    assert entry["title"] == "Weekly review - 2026-11-22 09:00 | tag=work"
    assert entry["path"] == str(report.resolve())
    assert entry["period_days"] == 7
    assert entry["entities"] == 2
    assert entry["connections"] == 1
    assert entry["sha256"] == hashlib.sha256(report.read_bytes()).hexdigest()
    assert (tmp_path / "reports.json").is_file()


def test_record_reuses_id_and_non_mapping_counts_fallback(tmp_path):
    report, archive, review = _setup(tmp_path)
    first = archive.record(
        report, review, exported_at="2026-11-22T10:00:00")
    second = archive.record(
        report, review, exported_at="2026-11-22T11:00:00")
    assert first["id"] == second["id"] == "w0001"
    assert len(archive.reports) == 1
    bad_review = dict(review)
    bad_review["task_counts"] = "not-a-mapping"
    other = tmp_path / "other.md"
    other.write_text("# Other\n", encoding="utf-8")
    entry = archive.record(
        other, bad_review, exported_at="2026-11-22T12:00:00")
    assert entry["task_counts"] == {}
