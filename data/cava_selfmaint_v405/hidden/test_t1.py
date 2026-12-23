"""Hidden audit61 tests 2/4: priority._tags oversized-int JSON tags.

Target: atomzero/priority.py::_tags() (used by score_task/rank_tasks). A
record tag field stored as JSON text is parsed with json.loads inside
`except json.JSONDecodeError`. A JSON integer literal beyond Python's
integer-string digit limit makes json.loads raise a plain ValueError (not
JSONDecodeError), escaping _tags() and crashing score_task()/rank_tasks()
instead of treating the malformed tag JSON as empty like invalid JSON syntax.
Valid JSON tag strings, lists and malformed-syntax fallback stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from atomzero.priority import _tags, rank_tasks, score_task


HUGE = "9" * 5000
NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


def _record(**fields):
    record = {"id": "t1", "text": "ship report"}
    record.update(fields)
    return record


# ---------------------------------------------------------------- defects

def test_defect_huge_int_json_list_tags_returns_empty_set():
    assert _tags(_record(tags="[" + HUGE + "]")) == set()


def test_defect_huge_int_json_scalar_tags_returns_empty_set():
    assert _tags(_record(tags=HUGE)) == set()


def test_defect_negative_huge_int_json_tags_returns_empty_set():
    assert _tags(_record(tags="[" + "-" + HUGE + "]")) == set()


def test_defect_huge_int_json_object_tags_returns_empty_set():
    assert _tags(_record(tags='{"n": ' + HUGE + "}")) == set()


def test_defect_score_task_with_huge_int_json_tags_does_not_raise():
    result = score_task(_record(tags="[" + HUGE + "]"), now=NOW)
    assert result["score"] == 2.0
    assert result["reasons"] == []


def test_defect_rank_tasks_with_huge_int_json_tags_does_not_raise():
    records = [
        _record(id="bad", tags="[" + HUGE + "]"),
        _record(id="urgent", tags=["priority:high"]),
    ]
    ranked = rank_tasks(records, now=NOW)
    assert [row["id"] for row in ranked] == ["urgent", "bad"]
    assert ranked[0]["score"] == 3.0
    assert ranked[1]["score"] == 2.0


def test_defect_mixed_valid_and_huge_json_text_falls_back_empty():
    tags = '["priority:high", ' + HUGE + "]"
    assert _tags(_record(tags=tags)) == set()
    result = score_task(_record(tags=tags), now=NOW)
    assert result["score"] == 2.0
    assert result["reasons"] == []


# ---------------------------------------------------------------- controls

def test_control_valid_json_string_tags_are_used():
    record = _record(tags='["priority:high", "due:2025-12-25"]')
    assert _tags(record) == {"priority:high", "due:2025-12-25"}
    result = score_task(record, now=NOW)
    assert result["score"] == 5.0
    assert result["reasons"] == ["priority:high", "overdue:2025-12-25"]


def test_control_invalid_json_syntax_tags_fall_back_empty():
    assert _tags(_record(tags="{bad json")) == set()
    assert score_task(_record(tags="{bad json"), now=NOW)["score"] == 2.0


def test_control_non_list_json_object_tags_ignored():
    assert _tags(_record(tags='{"priority:high": true}')) == set()


def test_control_plain_non_json_tag_string_ignored():
    assert _tags(_record(tags="priority:high")) == set()


def test_control_normal_list_and_tuple_tags_preserved():
    assert _tags(_record(tags=["priority:low", "x"])) == {
        "priority:low", "x"}
    assert _tags(_record(tags=("priority:critical",))) == {
        "priority:critical"}


def test_control_missing_or_non_collection_tags_ignored():
    for record in (_record(), _record(tags=[]), _record(tags=None),
                   _record(tags=5), _record(tags={"a": 1})):
        assert _tags(record) == set()
