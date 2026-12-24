"""Hidden audit81 tests: version_diff.diff_blocks input type validation.

Target: atomzero/version_diff.py::diff_blocks. Inputs are passed to
SequenceMatcher without validation: non-sequences leak TypeError, strings are
char-diffed silently, and lists with non-string items (including unhashable
dicts) produce corrupt entries or TypeError. Non-list/non-string inputs must
raise ValueError; valid list/tuple string blocks keep the same diff output.
"""
from __future__ import annotations

import pytest

from atomzero.version_diff import diff_blocks


# ---------------------------------------------------------------- defects

def test_defect_none_and_scalar_inputs_raise_value_error():
    with pytest.raises(ValueError):
        diff_blocks(None, [])
    with pytest.raises(ValueError):
        diff_blocks([], None)
    with pytest.raises(ValueError):
        diff_blocks(5, [])
    with pytest.raises(ValueError):
        diff_blocks({}, [])


def test_defect_string_inputs_raise_value_error_not_char_diff():
    with pytest.raises(ValueError):
        diff_blocks("ab", "ac")
    with pytest.raises(ValueError):
        diff_blocks("abc", ["a"])


def test_defect_list_with_non_string_items_raises():
    with pytest.raises(ValueError):
        diff_blocks([1], [2])
    with pytest.raises(ValueError):
        diff_blocks([None], ["a"])
    with pytest.raises(ValueError):
        diff_blocks([{"x": 1}], [{"y": 2}])
    with pytest.raises(ValueError):
        diff_blocks(["a", 1], ["b", "c"])


def test_defect_set_inputs_raise():
    with pytest.raises(ValueError):
        diff_blocks({"a"}, {"b"})


# ---------------------------------------------------------------- controls

def test_control_valid_replace_diff_unchanged():
    assert diff_blocks(["a", "b"], ["a", "x"]) == {
        "added": [], "removed": [],
        "changed": [{"old": "b", "new": "x"}],
        "unchanged": 1, "similarity": 0.5,
    }


def test_control_valid_insert_and_delete_unchanged():
    inserted = diff_blocks(["a"], ["a", "b"])
    assert inserted["added"] == ["b"]
    assert inserted["removed"] == []
    assert inserted["unchanged"] == 1
    deleted = diff_blocks(["a", "b"], ["a"])
    assert deleted["removed"] == ["b"]
    assert deleted["added"] == []
    assert deleted["unchanged"] == 1


def test_control_identical_lists_unchanged():
    result = diff_blocks(["a", "b", "c"], ["a", "b", "c"])
    assert result["added"] == []
    assert result["removed"] == []
    assert result["changed"] == []
    assert result["unchanged"] == 3
    assert result["similarity"] == 1.0


def test_control_tuple_inputs_accepted_like_lists():
    assert diff_blocks(("a", "b"), ("a", "x")) == diff_blocks(
        ["a", "b"], ["a", "x"])


def test_control_empty_lists_unchanged():
    result = diff_blocks([], [])
    assert result["added"] == []
    assert result["removed"] == []
    assert result["changed"] == []
    assert result["unchanged"] == 0
