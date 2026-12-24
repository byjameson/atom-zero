"""Hidden audit84 tests: briefing.render_weekly_markdown task_counts mapping.

Target: atomzero/briefing.py::render_weekly_markdown. `counts =
review.get("task_counts", {})` only defaults for a missing key; explicit None,
list, string, int or bool is later passed to counts.get() and raises
AttributeError. Non-mapping task_counts must render zero counts; valid dicts,
missing keys, titles, tasks and other sections stay unchanged.
"""
from __future__ import annotations

import copy

from atomzero.briefing import render_weekly_markdown


# ---------------------------------------------------------------- defects

def test_defect_none_task_counts_renders_zeros():
    text = render_weekly_markdown({"task_counts": None})
    assert "- Open: 0" in text
    assert "- Completed in the last 7 days: 0" in text
    assert "- Completed total: 0" in text


def test_defect_list_task_counts_renders_zeros():
    text = render_weekly_markdown(
        {"task_counts": [1, 2], "period_days": 3})
    assert "- Open: 0" in text
    assert "- Completed in the last 3 days: 0" in text
    assert "- Completed total: 0" in text


def test_defect_string_int_bool_task_counts_render_zeros():
    for bad in ("bad", 5, True):
        text = render_weekly_markdown({"task_counts": bad})
        assert "- Open: 0" in text
        assert "- Completed total: 0" in text


def test_defect_malformed_task_counts_keeps_other_sections():
    text = render_weekly_markdown(
        {"task_counts": None, "generated": "2026-12-24"})
    assert "## Tags" in text
    assert "## Tag audit" in text
    assert "## Scoreboard" in text
    assert text.startswith("# Weekly review - 2026-12-24")


# ---------------------------------------------------------------- controls

def test_missing_task_counts_defaults_to_zeros():
    text = render_weekly_markdown({"generated": "2026-12-24"})
    assert "- Open: 0" in text
    assert "- Completed in the last 7 days: 0" in text
    assert "- Completed total: 0" in text


def test_valid_dict_counts_preserved():
    text = render_weekly_markdown({
        "generated": "2026-12-24",
        "task_counts": {"open": 2, "completed_recent": 1,
                        "completed_total": 3},
    })
    assert "- Open: 2" in text
    assert "- Completed in the last 7 days: 1" in text
    assert "- Completed total: 3" in text


def test_partial_dict_defaults_missing_keys_to_zero():
    text = render_weekly_markdown(
        {"task_counts": {"open": 4}, "period_days": 5})
    assert "- Open: 4" in text
    assert "- Completed in the last 5 days: 0" in text
    assert "- Completed total: 0" in text


def test_review_dict_not_mutated():
    review = {"generated": "2026-12-24", "task_counts": None,
              "open_tasks": []}
    before = copy.deepcopy(review)
    render_weekly_markdown(review)
    assert review == before


def test_title_sort_and_tag_suffix_unchanged():
    text = render_weekly_markdown({
        "generated": "2026-12-24", "sort": "priority", "tag": "work",
        "task_counts": {"open": 1},
    })
    assert text.splitlines()[0] == (
        "# Weekly review - 2026-12-24 | sort=priority | tag=work")


def test_open_tasks_rendering_unchanged():
    text = render_weekly_markdown({
        "generated": "2026-12-24",
        "task_counts": {"open": 1},
        "open_tasks": [{"id": 7, "text": "Ship release"}],
    })
    assert "- [ ] **#7** Ship release" in text


def test_empty_lists_render_none_placeholders():
    text = render_weekly_markdown({"task_counts": {}})
    assert "### Open" in text
    assert "- None" in text


def test_empty_events_still_render_none_audit():
    text = render_weekly_markdown(
        {"task_counts": [], "tag_audit": [], "tags": []})
    assert "## Tag audit (0)" in text
    assert "- None" in text
