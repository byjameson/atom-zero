"""Hidden tests for hf_backend.normalize_messages None pair content.

Defect: the dict branch drops a message whose content is None, but the
(role, content) pair/list branch calls str(item[1]).strip() unconditionally, so
a None content becomes the literal string "None" and is sent as a chat turn.
"""
from __future__ import annotations

from atomzero.hf_backend import normalize_messages


def test_pair_with_none_content_is_dropped():
    assert normalize_messages([("assistant", None)]) == []


def test_top_level_pair_with_none_content_is_dropped():
    assert normalize_messages(("user", None)) == []


def test_list_pair_with_none_content_is_dropped():
    assert normalize_messages([["assistant", None]]) == []


def test_mixed_messages_skip_none_pair_content():
    out = normalize_messages([
        {"role": "user", "content": "hello"},
        ("assistant", None),
        ("user", "again"),
        ["assistant", None],
        {"role": "assistant", "content": None},
    ])
    assert out == [
        {"role": "user", "content": "hello"},
        {"role": "user", "content": "again"},
    ]


def test_control_dict_none_content_is_still_dropped():
    assert normalize_messages([
        {"role": "assistant", "content": None},
        {"role": "user", "content": "ok"},
    ]) == [{"role": "user", "content": "ok"}]


def test_control_pair_content_is_trimmed_and_preserved():
    assert normalize_messages([
        ("user", "  hi there  "),
        ["assistant", "ok"],
    ]) == [
        {"role": "user", "content": "hi there"},
        {"role": "assistant", "content": "ok"},
    ]


def test_control_numeric_zero_pair_content_is_preserved():
    assert normalize_messages([("user", 0)]) == [
        {"role": "user", "content": "0"}]


def test_control_strings_dicts_and_top_level_tuple_unchanged():
    assert normalize_messages("hello") == [
        {"role": "user", "content": "hello"}]
    assert normalize_messages(("user", "again")) == [
        {"role": "user", "content": "again"}]
    assert normalize_messages(
        {"role": "assistant", "content": "hi"}) == [
        {"role": "assistant", "content": "hi"}]
    assert normalize_messages(None) == []


def test_control_whitespace_pair_is_still_dropped():
    assert normalize_messages([("user", "   ")]) == []
