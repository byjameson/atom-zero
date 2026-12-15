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
        report.write_text(
            f"# {name}\n" + "x" * len(name), encoding="utf-8")
        archive.record(report, _review(), exported_at=exported_at)
    return archive


def test_list_newest_and_oldest_order_by_instant(tmp_path):
    archive = _archive(tmp_path, (
        ("offset", "2026-11-22T10:00:00+02:00"),
        ("utc", "2026-11-22T09:00:00Z"),
        ("fractional", "2026-11-22T08:30:00.500+00:00"),
    ))
    assert [item["name"] for item in archive.list(order="newest")] == [
        "utc.md", "fractional.md", "offset.md"]
    assert [item["name"] for item in archive.list(order="oldest")] == [
        "offset.md", "fractional.md", "utc.md"]


def test_canonical_naive_timestamps_and_largest_still_work(tmp_path):
    archive = _archive(tmp_path, (
        ("a", "2026-11-21T09:00:00"),
        ("b", "2026-11-22T09:00:00"),
        ("c", "2026-11-23T09:00:00"),
    ))
    assert [item["name"] for item in archive.list(order="newest")] == [
        "c.md", "b.md", "a.md"]
    assert [item["name"] for item in archive.list(order="oldest")] == [
        "a.md", "b.md", "c.md"]
    assert [item["name"] for item in archive.list(order="largest")] == [
        "c.md", "b.md", "a.md"]
