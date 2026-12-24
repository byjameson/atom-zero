"""Hidden audit87 tests: weekly_reports.WeeklyReportArchive.list nonfinite limit."""
from __future__ import annotations

from decimal import Decimal

from atomzero.weekly_reports import WeeklyReportArchive


def _archive(tmp_path):
    archive = WeeklyReportArchive(tmp_path / "weekly_index.json")
    first = tmp_path / "first.md"
    first.write_text("first report", encoding="utf-8")
    second = tmp_path / "second.md"
    second.write_text("second report with more words", encoding="utf-8")
    archive.record(first, {"task_counts": {}},
                   exported_at="2024-01-01T00:00:00Z")
    archive.record(second, {"task_counts": {}},
                   exported_at="2024-01-02T00:00:00Z")
    return archive


def test_list_limit_pos_inf_falls_back(tmp_path):
    archive = _archive(tmp_path)
    assert len(archive.list(limit=float("inf"))) == 2


def test_list_limit_neg_inf_falls_back(tmp_path):
    archive = _archive(tmp_path)
    assert len(archive.list(limit=float("-inf"))) == 2


def test_list_limit_overflow_literal_falls_back(tmp_path):
    archive = _archive(tmp_path)
    assert len(archive.list(limit=1e309)) == 2


def test_list_limit_decimal_pos_inf_falls_back(tmp_path):
    archive = _archive(tmp_path)
    assert len(archive.list(limit=Decimal("Infinity"))) == 2


def test_list_limit_decimal_neg_inf_falls_back(tmp_path):
    archive = _archive(tmp_path)
    assert len(archive.list(limit=Decimal("-Infinity"))) == 2


def test_list_limit_nan_falls_back(tmp_path):
    archive = _archive(tmp_path)
    assert len(archive.list(limit=float("nan"))) == 2


def test_list_limit_none_falls_back(tmp_path):
    archive = _archive(tmp_path)
    assert len(archive.list(limit=None)) == 2


def test_list_limit_bad_string_falls_back(tmp_path):
    archive = _archive(tmp_path)
    assert len(archive.list(limit="not-a-limit")) == 2


def test_list_limit_object_falls_back(tmp_path):
    archive = _archive(tmp_path)
    assert len(archive.list(limit=object())) == 2


def test_list_limit_zero_clamps_to_one(tmp_path):
    archive = _archive(tmp_path)
    result = archive.list(limit=0)
    assert len(result) == 1
    assert result[0]["id"] == "w0002"


def test_list_limit_huge_int_clamps_to_hundred(tmp_path):
    archive = _archive(tmp_path)
    assert len(archive.list(limit=10**9)) == 2


def test_list_limit_one_oldest_still_orders(tmp_path):
    archive = _archive(tmp_path)
    result = archive.list(limit=1, order="oldest", tag="all")
    assert [entry["id"] for entry in result] == ["w0001"]
