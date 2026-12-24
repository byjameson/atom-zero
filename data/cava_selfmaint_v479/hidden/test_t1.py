"""Hidden audit79 tests: briefing._weekly_report_line malformed task_counts.

Target: atomzero/briefing.py::_weekly_report_line. counts =
item.get("task_counts", {}) does not guard a present-but-malformed value:
None/list/int/str reach counts.get("open", 0) and raise AttributeError,
crashing render_weekly_report_index/preview on corrupt archive metadata.
Malformed task_counts must be treated as empty; valid dict counts and line
formatting stay unchanged.
"""
from __future__ import annotations

from atomzero.briefing import _weekly_report_line, render_weekly_report_index


# ---------------------------------------------------------------- defects

def test_defect_none_task_counts_no_crash():
    line = _weekly_report_line({"id": "w1", "task_counts": None})
    assert "w1" in line
    assert "0 open" in line


def test_defect_list_task_counts_treated_as_empty():
    line = _weekly_report_line({"id": "w2", "task_counts": [2]})
    assert "w2" in line
    assert "0 open" in line


def test_defect_int_task_counts_treated_as_empty():
    line = _weekly_report_line({"id": "w3", "task_counts": 2})
    assert "w3" in line
    assert "0 open" in line


def test_defect_string_task_counts_treated_as_empty():
    line = _weekly_report_line({"id": "w4", "task_counts": "3"})
    assert "w4" in line
    assert "0 open" in line


def test_defect_render_weekly_report_index_malformed_entry():
    text = render_weekly_report_index(
        [
            {"id": "w1", "task_counts": None},
            {"id": "w2", "task_counts": {"open": 4}},
        ],
        "index.json",
    )
    assert "- w1 |  | last 7 days | 0 open" in text
    assert "- w2 |  | last 7 days | 4 open" in text


# ---------------------------------------------------------------- controls

def test_control_valid_task_counts_line_unchanged():
    line = _weekly_report_line({
        "id": "w1",
        "exported_at": "2026-01-02",
        "period_days": 7,
        "task_counts": {"open": 3},
        "recent_source_count": 2,
        "path": "x.json",
    })
    assert line == (
        "- w1 | 2026-01-02 | last 7 days | 3 open | "
        "2 source(s) | x.json")


def test_control_missing_open_key_defaults_zero():
    line = _weekly_report_line({"id": "w2", "task_counts": {"done": 4}})
    assert "2 open" not in line
    assert "0 open" in line


def test_control_missing_task_counts_defaults_zero():
    line = _weekly_report_line({"id": "w3"})
    assert "0 open" in line


def test_control_missing_marker_tag_and_recent_zero_unchanged():
    line = _weekly_report_line({
        "id": "w4",
        "task_counts": {"open": 1},
        "exists": False,
        "tag": "ops",
        "period_days": 14,
    })
    assert "14 days" in line
    assert "tag=ops" in line
    assert "1 open" in line
    assert "0 source(s)" in line
    assert line.endswith("[missing]")


def test_control_render_weekly_report_index_valid_entries():
    text = render_weekly_report_index(
        [{"id": "w1", "task_counts": {"open": 2}, "path": "r.json"}],
        "index.json",
    )
    assert text.startswith(
        "Weekly report archive: index.json | sort: newest")
    assert (
        "- w1 |  | last 7 days | 2 open | 0 source(s) | r.json" in text)
