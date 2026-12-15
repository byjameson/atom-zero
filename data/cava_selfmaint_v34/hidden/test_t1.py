import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.weekly_reports import WeeklyReportArchive

REVIEW = {"generated": "2026-12-01 09:00",
          "task_counts": {"open": 1, "done": 2}}


def _archive(tmp_path):
    report = tmp_path / "weekly.md"
    report.write_text("# Weekly\n", encoding="utf-8")
    return WeeklyReportArchive(tmp_path / "reports.json"), report


def _record(archive, report):
    return archive.record(report, dict(REVIEW),
                          exported_at="2026-12-01T10:00:00")


def test_record_result_has_independent_task_counts(tmp_path):
    archive, report = _archive(tmp_path)
    created = _record(archive, report)
    created["task_counts"]["open"] = 99
    created["task_counts"]["extra"] = 1
    stored = next(item for item in archive.reports
                  if item["id"] == created["id"])
    assert stored["task_counts"] == {"open": 1, "done": 2}


def test_get_result_has_independent_task_counts(tmp_path):
    archive, report = _archive(tmp_path)
    created = _record(archive, report)
    entry = archive.get(created["id"])
    entry["task_counts"]["open"] = 99
    stored = next(item for item in archive.reports
                  if item["id"] == created["id"])
    assert stored["task_counts"] == {"open": 1, "done": 2}


def test_record_fields_and_id_reuse_preserved(tmp_path):
    archive, report = _archive(tmp_path)
    created = _record(archive, report)
    assert created["generated"] == "2026-12-01 09:00"
    assert created["task_counts"] == {"open": 1, "done": 2}
    assert created["title"] == "Weekly review - 2026-12-01 09:00"
    assert created["exported_at"] == "2026-12-01T10:00:00"
    assert created["path"].endswith("weekly.md")
    again = _record(archive, report)
    assert again["id"] == created["id"]
    assert archive.get(created["id"])["sha256"] == created["sha256"]


def test_get_shape_and_missing_error_preserved(tmp_path):
    archive, report = _archive(tmp_path)
    created = _record(archive, report)
    entry = archive.get(created["id"])
    assert set(entry) == set(created)
    assert entry["task_counts"] == {"open": 1, "done": 2}
    try:
        archive.get("nope")
    except Exception as exc:
        assert "not found" in str(exc)
    else:
        raise AssertionError("missing id must raise")
