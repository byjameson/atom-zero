import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.weekly_reports import WeeklyReportArchive


def _review():
    return {
        "generated": "2026-11-22 09:00",
        "period_days": 7,
        "task_counts": {"open": 1, "completed_recent": 1,
                        "completed_total": 2},
        "pending_gap_count": 0,
        "recent_source_count": 1,
        "graph": {"entities": [], "connections": []},
    }


def _archive(tmp_path, entries):
    archive = WeeklyReportArchive(tmp_path / "weekly_reports.json")
    for name, exported_at in entries:
        report = tmp_path / f"{name}.md"
        report.write_text(f"# {name}\n", encoding="utf-8")
        archive.record(report, _review(), exported_at=exported_at)
    return archive


def test_keep_split_selects_newest_by_utc_instant(tmp_path):
    archive = _archive(tmp_path, (
        ("offset", "2026-11-22T10:00:00+02:00"),
        ("utc", "2026-11-22T09:00:00Z"),
        ("fractional", "2026-11-22T08:30:00.500+00:00"),
    ))
    # UTC instants: utc 09:00 > fractional 08:30:00.5 > offset 08:00.
    assert [item["name"] for item in archive.keep_preview(2)] == [
        "offset.md"]
    assert archive.keep(2) == 1
    assert archive.count() == 2
    assert [item["name"] for item in archive.keep_preview(1)] == [
        "fractional.md"]
    assert archive.keep(1) == 1
    assert archive.keep_preview(1) == []


def test_canonical_naive_and_invalid_timestamps_keep_behavior(tmp_path):
    path = tmp_path / "weekly_reports.json"
    entries = [
        {"id": "w0001", "name": "old.md", "path": "",
         "exported_at": "2026-11-21T09:00:00", "size_bytes": 1},
        {"id": "w0002", "name": "new.md", "path": "",
         "exported_at": "2026-11-22T09:00:00", "size_bytes": 1},
        {"id": "w0003", "name": "invalid.md", "path": "",
         "exported_at": "not-a-date", "size_bytes": 1},
        {"id": "w0004", "name": "missing.md", "path": "",
         "exported_at": "", "size_bytes": 1},
    ]
    path.write_text(json.dumps({"version": 1, "reports": entries}),
                    encoding="utf-8")
    archive = WeeklyReportArchive(path)
    preview = archive.keep_preview(2)
    assert len(preview) == 2
    assert {item["name"] for item in preview} == {
        "invalid.md", "missing.md"}
    preview = archive.keep_preview(1)
    assert {item["name"] for item in preview} == {
        "old.md", "invalid.md", "missing.md"}
    assert archive.keep(2) == 2
    assert archive.count() == 2
    assert [item["name"] for item in archive.keep_preview(1)] == [
        "old.md"]
