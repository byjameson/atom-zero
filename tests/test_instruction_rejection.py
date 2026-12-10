"""Tests for the instruction rejection-sampling prompt bank and checker."""
from __future__ import annotations

from research.instruction_rejection import (SELF_TESTS, build_rows,
                                            check_reply)


def test_prompt_bank_counts_and_types() -> None:
    train, holdout = build_rows()
    assert len(train) == 130
    assert len(holdout) == 65
    assert len({row["type"] for row in train}) == 13
    assert len({row["type"] for row in holdout}) == 13


def test_train_and_holdout_are_disjoint() -> None:
    train, holdout = build_rows()
    train_prompts = {row["prompt"] for row in train}
    holdout_prompts = {row["prompt"] for row in holdout}
    assert not (train_prompts & holdout_prompts)


def test_rule_checker_accepts_good_and_rejects_bad() -> None:
    for kind, check, good, bad in SELF_TESTS:
        row = {"type": kind, "check": check}
        assert check_reply(row, good)[0] is True, kind
        assert check_reply(row, bad)[0] is False, kind


def test_min_items_counts_numbered_and_bulleted_lists() -> None:
    row = {"type": "min_items", "check": {"min_items": 4}}
    assert check_reply(row, "1. a\n2. b\n3. c\n4. d")[0] is True
    assert check_reply(row, "- a\n- b\n- c\n- d")[0] is True
    assert check_reply(row, "a, b, c and d")[0] is True
    assert check_reply(row, "a and b")[0] is False
    assert check_reply(row, "1. a\n2. b\n3. c")[0] is False
