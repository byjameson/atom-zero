"""Gate-overlap audit handles both user rows and multi-turn messages."""

from __future__ import annotations

from research.audit_gate_overlap import norm, prompt_keys


def test_prompt_keys_reads_user_field() -> None:
    assert prompt_keys({"user": "  Hello   World "}) == ["hello world"]


def test_prompt_keys_reads_all_user_turns() -> None:
    row = {"messages": [
        {"role": "user", "content": "First"},
        {"role": "assistant", "content": "Answer"},
        {"role": "user", "content": "Second"},
    ]}
    assert prompt_keys(row) == ["first", "second"]


def test_prompt_keys_ignores_empty_rows() -> None:
    assert prompt_keys({}) == []
    assert norm(None) == ""
