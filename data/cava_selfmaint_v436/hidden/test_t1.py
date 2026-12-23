"""Hidden audit69 tests: undo_delete_task_tag non-finite id overflow.

Target: atomzero/briefing.py::undo_delete_task_tag(). Both id conversions
call int(...) inside except (TypeError, ValueError); a persisted JSON id such
as 1e400 loads as float('inf') and int() raises OverflowError, escaping undo
instead of skipping the malformed id like other invalid ids. Non-finite ids
must be ignored while valid tasks still restore and existing undo/audit
behavior stays unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import json

import pytest

from atomzero.briefing import (
    TASK_TAG_LIMIT,
    delete_task_tag,
    undo_delete_task_tag,
)


def _session(tasks, entries, tag="work"):
    return {
        "tasks": tasks,
        "tag_delete_undo": {
            "tag": tag,
            "deleted_at": "2026-12-24T00:00:00",
            "tasks": entries,
        },
    }


# ---------------------------------------------------------------- defects

def test_defect_session_task_positive_infinity_skipped_valid_restored():
    session = _session(
        [{"id": float("inf"), "tags": []}, {"id": 2, "tags": []}],
        [{"id": float("inf"), "tags": ["work"]},
         {"id": 2, "tags": ["work"]}])
    result = undo_delete_task_tag(session)
    assert result["restored"] == 1
    assert result["task_ids"] == [2]
    assert session["tasks"][0]["tags"] == []
    assert session["tasks"][1]["tags"] == ["work"]


def test_defect_session_task_negative_infinity_skipped_valid_restored():
    session = _session(
        [{"id": float("-inf"), "tags": []}, {"id": 5, "tags": []}],
        [{"id": 5, "tags": ["work"]}])
    result = undo_delete_task_tag(session)
    assert result["restored"] == 1
    assert result["task_ids"] == [5]
    assert session["tasks"][1]["tags"] == ["work"]


def test_defect_snapshot_entry_positive_infinity_ignored():
    session = _session(
        [{"id": 3, "tags": []}],
        [{"id": float("inf"), "tags": ["work"]},
         {"id": 3, "tags": ["work"]}])
    result = undo_delete_task_tag(session)
    assert result["restored"] == 1
    assert result["task_ids"] == [3]
    assert session["tasks"][0]["tags"] == ["work"]


def test_defect_snapshot_entry_negative_infinity_ignored():
    session = _session(
        [{"id": 3, "tags": []}],
        [{"id": float("-inf"), "tags": ["work"]},
         {"id": 3, "tags": ["work"]}])
    result = undo_delete_task_tag(session)
    assert result["restored"] == 1
    assert result["task_ids"] == [3]


def test_defect_json_literal_1e400_session_and_snapshot_ids():
    raw = (
        '{"tasks": [{"id": 1e400, "tags": []}, {"id": 7, "tags": []}], '
        '"tag_delete_undo": {"tag": "work", "deleted_at": "x", '
        '"tasks": [{"id": 1e400, "tags": ["work"]}, '
        '{"id": 7, "tags": ["work"]}]}}')
    session = json.loads(raw)
    assert session["tasks"][0]["id"] == float("inf")
    result = undo_delete_task_tag(session)
    assert result["restored"] == 1
    assert result["task_ids"] == [7]
    assert session["tasks"][1]["tags"] == ["work"]


def test_defect_json_literal_negative_1e400_snapshot_entry():
    raw = (
        '{"tasks": [{"id": 4, "tags": []}], '
        '"tag_delete_undo": {"tag": "work", "deleted_at": "x", '
        '"tasks": [{"id": -1e400, "tags": ["work"]}, '
        '{"id": 4, "tags": ["work"]}]}}')
    session = json.loads(raw)
    result = undo_delete_task_tag(session)
    assert result["restored"] == 1
    assert result["task_ids"] == [4]


def test_defect_mixed_nonfinite_and_invalid_ids_still_restore_valid():
    session = _session(
        [{"id": float("inf"), "tags": []},
         {"id": "bad", "tags": []},
         {"id": 10, "tags": []},
         {"text": "no id", "tags": []}],
        [{"id": float("-inf"), "tags": ["work"]},
         {"id": 10, "tags": ["work"]},
         {"id": "bad", "tags": ["work"]}])
    result = undo_delete_task_tag(session)
    assert result["restored"] == 1
    assert result["task_ids"] == [10]
    assert session["tasks"][2]["tags"] == ["work"]


# ---------------------------------------------------------------- controls

def test_control_normal_delete_and_undo_round_trip():
    session = {"tasks": [
        {"id": 1, "tags": ["work", "home"]},
        {"id": 2, "tags": ["home"]},
    ]}
    deleted = delete_task_tag(session, "work")
    assert deleted["updated"] == 1
    assert session["tasks"][0]["tags"] == ["home"]
    result = undo_delete_task_tag(session)
    assert result["restored"] == 1
    assert result["task_ids"] == [1]
    assert session["tasks"][0]["tags"] == ["work", "home"]
    assert session["tasks"][1]["tags"] == ["home"]
    assert "tag_delete_undo" not in session
    assert session["tag_audit"][-1]["action"] == "undo_tag_delete"


def test_control_already_tagged_and_full_task_limit_unchanged():
    session = _session(
        [{"id": 1, "tags": ["work"]},
         {"id": 2, "tags": [f"t{index}" for index in range(TASK_TAG_LIMIT)]},
         {"id": 3, "tags": []}],
        [{"id": 1, "tags": ["work"]},
         {"id": 2, "tags": ["work"]},
         {"id": 3, "tags": ["work"]}])
    result = undo_delete_task_tag(session)
    assert result["already"] == [1]
    assert result["skipped"] == [2]
    assert result["restored"] == 1
    assert result["task_ids"] == [3]
    assert session["tasks"][2]["tags"] == ["work"]


def test_control_invalid_nonfinite_ids_ignored_without_changing_messages():
    session = _session([{"id": "x", "tags": []}], [{"id": None}])
    result = undo_delete_task_tag(session)
    assert result["restored"] == 0
    assert result["task_ids"] == []
    with pytest.raises(ValueError, match="no tag delete to undo"):
        undo_delete_task_tag({"tasks": []})
    with pytest.raises(ValueError, match="session tasks must be a list"):
        undo_delete_task_tag({"tasks": "bad", "tag_delete_undo": {
            "tag": "work", "tasks": []}})
