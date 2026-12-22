"""Hidden tests for WeeklyReportArchive.__init__ max_entries overflow.

Defect: the constructor clamps max_entries with max(1, min(int(max_entries),
500)) inside try/except (TypeError, ValueError). int(float('inf')) and
int(float('-inf')) raise OverflowError, so constructing the archive with a
non-finite configured max_entries crashes instead of falling back to the
documented default 50 like other invalid values.
"""
from __future__ import annotations

from atomzero.weekly_reports import WeeklyReportArchive


def test_init_positive_infinity_max_entries_falls_back_to_default(tmp_path):
    archive = WeeklyReportArchive(tmp_path / "inf.json",
                                  max_entries=float("inf"))
    assert archive.max_entries == 50
    assert archive.reports == []


def test_init_negative_infinity_max_entries_falls_back_to_default(tmp_path):
    archive = WeeklyReportArchive(tmp_path / "ninf.json",
                                  max_entries=float("-inf"))
    assert archive.max_entries == 50
    assert archive.reports == []


def test_init_infinity_archive_remains_usable(tmp_path):
    archive = WeeklyReportArchive(tmp_path / "usable.json",
                                  max_entries=float("inf"))
    assert archive.max_entries == 50
    report = tmp_path / "weekly.md"
    report.write_text("# Weekly\n", encoding="utf-8")
    entry = archive.record(report, {"generated": "2026-11-22 09:00"})
    assert entry["id"] == "w0001"
    assert archive.count() == 1
    assert archive.list()[0]["name"] == "weekly.md"


def test_control_other_invalid_max_entries_fall_back_to_default(tmp_path):
    for index, bad in enumerate((None, "not-a-number", [], {}, object(),
                                 float("nan"))):
        archive = WeeklyReportArchive(tmp_path / f"bad{index}.json",
                                      max_entries=bad)
        assert archive.max_entries == 50


def test_control_valid_max_entries_are_clamped(tmp_path):
    cases = ((0, 1), (-5, 1), (1, 1), (7, 7), (500, 500), (501, 500),
             ("12", 12), (3.9, 3))
    for index, (raw, expected) in enumerate(cases):
        archive = WeeklyReportArchive(tmp_path / f"ok{index}.json",
                                      max_entries=raw)
        assert archive.max_entries == expected


def test_control_huge_integer_max_entries_clamps_to_500(tmp_path):
    archive = WeeklyReportArchive(tmp_path / "huge.json",
                                  max_entries=10**400)
    assert archive.max_entries == 500


def test_control_default_max_entries_is_50(tmp_path):
    archive = WeeklyReportArchive(tmp_path / "default.json")
    assert archive.max_entries == 50
