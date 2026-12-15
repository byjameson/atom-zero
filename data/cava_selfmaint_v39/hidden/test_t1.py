import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.weekly_reports import WeeklyReportArchive


def _archive(tmp_path):
    archive = WeeklyReportArchive(tmp_path / "reports.json")
    ids = []
    for index in range(2):
        report = tmp_path / f"weekly{index}.md"
        report.write_text("# Weekly\n", encoding="utf-8")
        created = archive.record(
            report,
            {"generated": f"2026-12-0{index + 1} 09:00",
             "task_counts": {"open": index + 1}},
            exported_at=f"2026-12-0{index + 1}T10:00:00")
        ids.append(created["id"])
    return archive, ids


def test_keep_preview_copies_nested_task_counts(tmp_path):
    archive, ids = _archive(tmp_path)
    preview = archive.keep_preview(1)
    assert len(preview) == 1
    preview[0]["task_counts"]["open"] = 99
    stored = next(item for item in archive.reports
                  if item["id"] == preview[0]["id"])
    assert stored["task_counts"]["open"] == 1


def test_keep_preview_shape_preserved(tmp_path):
    archive, ids = _archive(tmp_path)
    preview = archive.keep_preview(1)
    assert preview[0]["id"] == ids[0]
    assert preview[0]["task_counts"] == {"open": 1}
    assert preview[0]["generated"] == "2026-12-01 09:00"
    assert {"id", "title", "path", "task_counts", "exported_at"} <= set(
        preview[0])


def test_keep_preview_does_not_remove_entries(tmp_path):
    archive, ids = _archive(tmp_path)
    archive.keep_preview(1)
    assert len(archive.reports) == 2
