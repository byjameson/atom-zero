"""Tests for the instruction-rejection v2 bank and checker fix."""
from __future__ import annotations

import json
from pathlib import Path

from research.instruction_rejection import (UNKNOWN_MARKERS,
                                            UNKNOWN_MARKERS_V2, check_reply)
from research.instruction_rejection_v2 import build_rows


def test_v2_counts_and_disjoint_holdout() -> None:
    train, holdout = build_rows()
    assert len(train) == 195
    assert len(holdout) == 65
    assert len({row["type"] for row in train}) == 13
    assert not ({row["prompt"] for row in train}
                & {row["prompt"] for row in holdout})


def test_v2_unknown_markers_are_strictly_wider() -> None:
    row = {"type": "unknown", "check": {}}
    for text in ("I can't find information about it.",
                 "I cannot look up historical records.",
                 "I was unable to verify that.",
                 "That information is not available to me."):
        assert check_reply(row, text, UNKNOWN_MARKERS_V2)[0], text
        assert not check_reply(row, text, UNKNOWN_MARKERS)[0], text
    assert not check_reply(row, "It happened in 1831.", UNKNOWN_MARKERS_V2)[0]


def test_v2_holdout_does_not_reuse_v1_holdout() -> None:
    _, holdout = build_rows()
    v1 = [json.loads(line) for line in Path(
        "data/instruction_rejection_v1/holdout.jsonl").read_text(
            encoding="utf-8").splitlines() if line.strip()]
    v1_prompts = {row["prompt"] for row in v1}
    assert not ({row["prompt"] for row in holdout} & v1_prompts)
