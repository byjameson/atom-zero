import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.weekly_reports import WeeklyReportArchive

REPORT_BODY = "# report\n" + "x" * 24


def _review():
    return {
        "generated": "2026-12-09 09:00",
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
        report.write_text(REPORT_BODY, encoding="utf-8")
        archive.record(report, _review(), exported_at=exported_at)
    return archive


def test_largest_orders_equal_sizes_by_instant(tmp_path):
    archive = _archive(tmp_path, (
        ("offset", "2026-12-09T00:00:00+02:00"),
        ("utc", "2026-12-08T23:00:00Z"),
        ("fractional", "2026-12-08T22:30:00.500+00:00"),
    ))
    # UTC instants: utc 23:00 > fractional 22:30:00.5 > offset 22:00.
    assert [item["name"] for item in archive.list(order="largest")] == [
        "utc.md", "fractional.md", "offset.md"]


def test_largest_canonical_naive_and_size_priority_unchanged(tmp_path):
    archive = _archive(tmp_path, (
        ("a", "2026-11-21T09:00:00"),
        ("b", "2026-11-22T09:00:00"),
        ("c", "2026-11-23T09:00:00"),
    ))
    assert [item["name"] for item in archive.list(order="largest")] == [
        "c.md", "b.md", "a.md"]

    big = WeeklyReportArchive(tmp_path / "big_reports.json")
    for name, body, exported_at in (
            ("small_new", b"#s\n", "2026-12-09T09:00:00"),
            ("large_old", b"#large\n" + b"x" * 20,
             "2026-12-08T09:00:00"),
            ("huge_invalid", b"#huge\n" + b"y" * 40,
             "not-a-timestamp")):
        report = tmp_path / f"big_{name}.md"
        report.write_bytes(body)
        big.record(report, _review(), exported_at=exported_at)
    assert [item["name"] for item in big.list(order="largest")] == [
        "big_huge_invalid.md", "big_large_old.md", "big_small_new.md"]
