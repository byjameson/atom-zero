"""Hidden audit75 tests: briefing._task_tags None/falsy metadata coercion.

Target: atomzero/briefing.py::_task_tags(). It filters with `str(value).strip()`
and renders with `str(value)`, so None/False/0 become literal tags
'none'/'false'/'0' instead of being skipped (sibling helpers use `or ""`).
Falsy tag values must be skipped while truthy tags, case folding, leading '#'
stripping, string splitting, labels and tag counts stay unchanged.
CPU-only deterministic.
"""
from __future__ import annotations

from atomzero.briefing import _tag_counts, _task_tag_label, _task_tags


# ---------------------------------------------------------------- defects

def test_defect_none_false_zero_tags_are_skipped():
    assert _task_tags({"tags": [None, False, 0]}) == []


def test_defect_mixed_falsy_and_truthy_tags():
    assert _task_tags({"tags": [None, False, 0, 12, "#Fix", "  ", "BUG"]}) == [
        "12", "fix", "bug"]


def test_defect_task_tag_label_skips_falsy_tags():
    assert _task_tag_label({"tags": [None, False, 0, "#Fix"]}) == \
        " [tags: fix]"
    assert _task_tag_label({"tags": [None, False, 0]}) == ""


def test_defect_tag_counts_ignore_falsy_tags():
    tasks = [
        {"tags": [None, False, 0, "Work"], "status": "open"},
        {"tags": ["work"], "status": "done"},
    ]
    counts = _tag_counts(tasks)
    assert [item["tag"] for item in counts] == ["work"]
    assert counts[0]["open"] == 1
    assert counts[0]["done"] == 1
    assert counts[0]["total"] == 2


# ---------------------------------------------------------------- controls

def test_control_string_tags_split_filter_and_normalize():
    assert _task_tags({"tags": " #Fix, BUG ,, "}) == ["fix", "bug"]


def test_control_list_and_tuple_tags_normalized():
    assert _task_tags({"tags": ["#Work", " home "]}) == ["work", "home"]
    assert _task_tags({"tags": ("Alpha", "BETA")}) == ["alpha", "beta"]


def test_control_truthy_numeric_tag_kept():
    assert _task_tags({"tags": [12, 3.5]}) == ["12", "3.5"]


def test_control_non_list_or_missing_tags_return_empty():
    assert _task_tags({}) == []
    assert _task_tags({"tags": None}) == []
    assert _task_tags({"tags": 5}) == []
    assert _task_tags({"tags": {"a": 1}}) == []


def test_control_valid_label_unchanged():
    assert _task_tag_label({"tags": ["Work", "#HOME"]}) == \
        " [tags: work, home]"
