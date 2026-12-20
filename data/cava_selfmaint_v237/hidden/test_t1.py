"""Hidden tests for hf_backend.normalize_messages top-level message inputs."""
from __future__ import annotations

import pytest

from atomzero.hf_backend import normalize_messages


@pytest.mark.parametrize(("value", "expected"), [
    ("hello", [{"role": "user", "content": "hello"}]),
    ({"role": "assistant", "content": "hi"},
     [{"role": "assistant", "content": "hi"}]),
    (("user", "again"), [{"role": "user", "content": "again"}]),
    ({"role": "user", "content": [{"text": "hi"}, {"text": "there"}]},
     [{"role": "user", "content": "hi there"}]),
])
def test_normalize_top_level_single_message(value, expected):
    assert normalize_messages(value) == expected


def test_control_none_and_empty_inputs_unchanged():
    assert normalize_messages(None) == []
    assert normalize_messages([]) == []
    assert normalize_messages("") == []


def test_control_list_of_mixed_messages_unchanged():
    out = normalize_messages([
        "hello",
        {"role": "assistant", "content": "hi"},
        ("user", "again"),
        {"role": "user", "content": "  "},
    ])
    assert out == [
        {"role": "user", "content": "hello"},
        {"role": "assistant", "content": "hi"},
        {"role": "user", "content": "again"},
    ]


def test_control_none_content_and_content_parts_in_list_unchanged():
    assert normalize_messages([
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": None},
    ]) == [{"role": "user", "content": "hi"}]
    assert normalize_messages([
        {"role": "user", "content": [{"type": "text", "text": "hi"}]},
    ]) == [{"role": "user", "content": "hi"}]
