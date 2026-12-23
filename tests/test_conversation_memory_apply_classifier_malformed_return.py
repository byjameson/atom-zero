"""Hidden audit63 tests: classifier malformed return fails closed.

Target: atomzero/conversation_memory.py::ConversationMemory._apply_classifier().
The callback return value is iterated without type validation: a bare string
is split into single-character tags, and a non-iterable result raises TypeError
out of add_turn after the records were created. Malformed classifier results
(str/bytes/mapping/non-iterable) must fail closed with no proposed tags, while
a list/tuple/set/generator of tag strings still adds tags as before.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import json

import pytest

from atomzero.conversation_memory import ConversationMemory


def _tags(mem, session="s", kind="task"):
    rows = mem.records(session, kind)
    return [json.loads(row["tags"]) for row in rows]


def _classifier_mem(value):
    mem = ConversationMemory(":memory:")
    mem.classifier = lambda text: value
    return mem


# ---------------------------------------------------------------- defects

def test_defect_string_classifier_does_not_split_characters():
    mem = _classifier_mem("release")
    mem.add_turn("s", "user", "check the release tasks")
    tags = _tags(mem)
    assert len(tags) == 1
    assert tags[0] == ["task"]


def test_defect_bytes_classifier_ignored():
    mem = _classifier_mem(b"release")
    mem.add_turn("s", "user", "check the release tasks")
    assert _tags(mem) == [["task"]]


def test_defect_int_classifier_does_not_raise():
    mem = _classifier_mem(42)
    result = mem.add_turn("s", "user", "check the release tasks")
    assert result["records"]
    assert _tags(mem) == [["task"]]


def test_defect_mapping_classifier_ignored():
    mem = _classifier_mem({"release": True, "deploy": True})
    mem.add_turn("s", "user", "check the release tasks")
    assert _tags(mem) == [["task"]]


def test_control_none_like_falsey_values_are_safe():
    for value in (0, False, "", None):
        mem = _classifier_mem(value)
        mem.add_turn("s", "user", "check the release tasks")
        assert _tags(mem) == [["task"]]


# ---------------------------------------------------------------- controls

def test_control_list_classifier_adds_tag():
    mem = _classifier_mem(["release"])
    mem.add_turn("s", "user", "check the release tasks")
    tags = _tags(mem)
    assert len(tags) == 1
    assert "task" in tags[0] and "release" in tags[0]


def test_control_tuple_and_set_classifier_add_tag():
    for value in (("release",), {"release"}):
        mem = _classifier_mem(value)
        mem.add_turn("s", "user", "check the release tasks")
        tags = _tags(mem)
        assert "release" in tags[0]


def test_control_generator_classifier_adds_tag():
    mem = _classifier_mem((tag for tag in ["release", "deploy"]))
    mem.add_turn("s", "user", "check the release tasks")
    tags = _tags(mem)
    assert "release" in tags[0] and "deploy" in tags[0]


def test_control_raising_classifier_is_ignored():
    def boom(text):
        raise RuntimeError("classifier down")

    mem = ConversationMemory(":memory:", classifier=boom)
    mem.add_turn("s", "user", "check the release tasks")
    assert _tags(mem) == [["task"]]


def test_control_blank_tags_ignored():
    mem = _classifier_mem(["  ", "", "release"])
    mem.add_turn("s", "user", "check the release tasks")
    tags = _tags(mem)
    assert "release" in tags[0]
    assert all(tag.strip() for tag in tags[0])


def test_control_no_classifier_unchanged():
    mem = ConversationMemory(":memory:")
    mem.add_turn("s", "user", "check the release tasks")
    assert _tags(mem) == [["task"]]
