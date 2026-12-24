"""Hidden audit81 tests: chat_human._task_label malformed tags guard.

Target: atomzero/chat_human.py::_task_label. Only ValueError is caught around
_normalize_tags; non-iterable tags raise TypeError, dicts leak keys as tags,
and bytes/bytearray iterate integers as tags. Malformed tags must yield no
tags suffix; valid list/string/None/missing tags and due/priority formatting
stay unchanged.
"""
from __future__ import annotations

from atomzero.chat_human import _task_label


def _task(**extra):
    task = {"id": 1, "text": "fix bug", "due": "", "priority": "normal"}
    task.update(extra)
    return task


# ---------------------------------------------------------------- defects

def test_defect_non_iterable_int_tags_no_crash():
    assert _task_label(_task(tags=5)) == "1 fix bug"
    assert _task_label(_task(tags=1.5)) == "1 fix bug"


def test_defect_bool_and_object_tags_no_crash():
    assert _task_label(_task(tags=True)) == "1 fix bug"
    assert _task_label(_task(tags=object())) == "1 fix bug"


def test_defect_dict_tags_do_not_leak_keys():
    assert _task_label(_task(tags={"urgent": 1})) == "1 fix bug"


def test_defect_bytes_and_bytearray_tags_do_not_leak_numbers():
    assert _task_label(_task(tags=b"work")) == "1 fix bug"
    assert _task_label(_task(tags=bytearray(b"work"))) == "1 fix bug"


# ---------------------------------------------------------------- controls

def test_control_valid_list_tags_normalized():
    assert _task_label(_task(tags=["Work", "#Home", "work"])) == (
        "1 fix bug [tags: work, home]")


def test_control_comma_string_tags_normalized():
    assert _task_label(_task(tags="work, home")) == (
        "1 fix bug [tags: work, home]")


def test_control_none_missing_empty_tags_plain_label():
    assert _task_label(_task(tags=None)) == "1 fix bug"
    assert _task_label(_task(tags=[])) == "1 fix bug"
    assert _task_label(_task(tags=())) == "1 fix bug"
    assert _task_label(_task()) == "1 fix bug"


def test_control_invalid_tag_elements_still_fallback():
    assert _task_label(_task(tags=["ok", "bad tag"])) == "1 fix bug"
    assert _task_label(_task(tags=["ok", "good_tag", "#two"])) == (
        "1 fix bug [tags: ok, good_tag, two]")


def test_control_due_and_priority_formatting_unchanged():
    assert _task_label(_task(priority="high", due="2099-01-01",
                             tags=["#Home"])) == (
        "1 [high] fix bug [tags: home] (due 2099-01-01)")


def test_control_non_tag_fields_unchanged():
    assert _task_label({"id": 7, "text": "Pay rent", "tags": 123}) == (
        "7 Pay rent")
