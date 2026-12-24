"""Hidden audit71 tests: WeeklyReportArchive._matches Turkish dotted I.

Target: atomzero/weekly_reports.py::WeeklyReportArchive._matches(). It uses
plain .lower(), so Turkish capital dotted I (U+0130) lowercases to "i" plus a
combining dot; an entry titled "Istanbul..." (dotted I) is not found by the
ASCII query "istanbul"/"Istanbul", and an ASCII-titled entry is not found by a
dotted-I query. Folding both sides with turkish_lower fixes ASCII/Turkish
search consistency; ASCII queries, empty queries, tags and absent fields stay
unchanged. CPU-only deterministic.
"""
from __future__ import annotations

import json

from atomzero.weekly_reports import WeeklyReportArchive

DOTTED_TITLE = "\u0130stanbul Weekly Review"


def _entry(**overrides):
    base = {
        "id": "w0001",
        "title": DOTTED_TITLE,
        "name": "rapor.md",
        "path": "rapor.md",
        "generated": "2026-01-01",
        "exported_at": "2026-01-02T00:00:00Z",
        "tag": "all",
    }
    base.update(overrides)
    return base


def _archive(tmp_path, entries=None):
    index = tmp_path / "weekly_reports.json"
    index.write_text(json.dumps({
        "version": 1,
        "reports": entries if entries is not None else [_entry()],
    }), encoding="utf-8")
    return WeeklyReportArchive(index)


# ---------------------------------------------------------------- defects

def test_defect_ascii_needle_matches_dotted_title_directly(tmp_path):
    archive = _archive(tmp_path)
    assert archive._matches(_entry(), "istanbul") is True
    assert archive._matches(_entry(), "Istanbul".lower()) is True


def test_defect_dotted_needle_matches_dotted_title_directly(tmp_path):
    archive = _archive(tmp_path)
    assert archive._matches(_entry(), "\u0130stanbul") is True
    assert archive._matches(_entry(), "\u0130STANBUL") is True


def test_defect_ascii_title_matches_dotted_lower_needle(tmp_path):
    archive = _archive(tmp_path)
    entry = _entry(title="Istanbul Weekly Review")
    assert archive._matches(entry, "\u0130STANBUL".lower()) is True


def test_defect_list_ascii_query_finds_dotted_title(tmp_path):
    archive = _archive(tmp_path)
    items = archive.list(query="istanbul")
    assert [item["id"] for item in items] == ["w0001"]
    items2 = archive.list(query="Istanbul")
    assert [item["id"] for item in items2] == ["w0001"]


def test_defect_count_ascii_query_finds_dotted_title(tmp_path):
    archive = _archive(tmp_path)
    assert archive.count(query="istanbul") == 1
    assert archive.count(query="WEEKLY") == 1


def test_defect_name_field_dotted_title_matches_ascii_query(tmp_path):
    archive = _archive(tmp_path, [_entry(title="", name="\u0130stanbul.md")])
    items = archive.list(query="istanbul")
    assert [item["id"] for item in items] == ["w0001"]


# ---------------------------------------------------------------- controls

def test_control_dotted_query_matches_dotted_title(tmp_path):
    archive = _archive(tmp_path)
    items = archive.list(query="\u0130STANBUL")
    assert [item["id"] for item in items] == ["w0001"]


def test_control_ascii_query_and_title_unchanged(tmp_path):
    archive = _archive(tmp_path, [_entry(title="Istanbul Weekly Review")])
    assert [item["id"] for item in archive.list(query="weekly")] == ["w0001"]
    assert archive.list(query="WEEKLY")[0]["id"] == "w0001"


def test_control_missing_query_returns_empty_and_count_zero(tmp_path):
    archive = _archive(tmp_path)
    assert archive.list(query="missing") == []
    assert archive.count(query="missing") == 0


def test_control_empty_query_returns_all_and_tag_filter_unchanged(tmp_path):
    entries = [_entry(), _entry(id="w0002", title="Other", tag="work")]
    archive = _archive(tmp_path, entries)
    assert len(archive.list(query="")) == 2
    filtered = archive.list(query="istanbul", tag="work")
    assert filtered == []
    assert archive.count(query="istanbul", tag="all") == 1


def test_control_absent_and_none_fields_do_not_inject_none(tmp_path):
    archive = _archive(tmp_path)
    entry = {"id": "w0001", "title": None, "path": None, "tag": None}
    assert archive._matches(entry, "none") is False
    assert archive._matches(entry, "") is True
