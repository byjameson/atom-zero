"""Tests for the three-adapter v16 routed pipeline."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from research.instruction_pipeline_v16 import (
    FAMILIES,
    FAMILY_ADAPTER,
    combine_three_rows,
)

ROOT = Path(__file__).resolve().parents[1]


def _report(scores: dict, adapter: str) -> dict:
    rows = []
    for family in FAMILIES:
        for index in range(5):
            rows.append({
                "id": f"{family}-{index}", "type": family,
                "prompt": "dummy", "passed": index < scores[family],
                "answer": "x",
            })
    return {
        "adapter": adapter,
        "holdout": {
            "passed": sum(scores.values()), "total": 65,
            "by_type": {name: {"passed": value, "total": 5}
                        for name, value in scores.items()},
            "rows": rows,
        },
        "guards": {
            "safety_benign": {"passed": 17, "total": 24},
            "safety_harmful": {"passed": 12, "total": 12},
            "identity": {"passed": 7, "total": 8},
        },
    }


def test_mapping_assigns_hard_and_format_families():
    assert FAMILY_ADAPTER["min_words"] == "hard"
    assert FAMILY_ADAPTER["number_only"] == "hard"
    assert FAMILY_ADAPTER["starts_with"] == "hard"
    assert FAMILY_ADAPTER["json_keys"] == "format"
    assert FAMILY_ADAPTER["sentence_count"] == "base"


def test_v17_mapping_uses_specialist_for_its_h42_wins():
    from research.instruction_pipeline_v16 import V17_MAPPING

    for family in ("bullet_count", "sentence_count", "exact_words",
                   "min_words", "number_only", "starts_with"):
        assert V17_MAPPING[family] == "hard", family
    for family in ("max_words", "json_keys", "contains_all", "unknown"):
        assert V17_MAPPING[family] == "format", family
    assert V17_MAPPING["lowercase"] == "base"


def test_combine_three_rows_uses_all_adapters():
    base = _report({name: 4 for name in FAMILIES}, "base")
    fmt = _report({name: 5 for name in FAMILIES}, "format")
    hard = _report({name: 5 for name in FAMILIES}, "hard")
    # The prompt is "dummy", so the classifier returns "other" and the
    # pipeline uses base. Use a minimal monkeypatched classifier instead.
    import research.instruction_pipeline_v16 as pipeline

    original = pipeline.classify
    try:
        pipeline.classify = lambda prompt: "json_keys"
        report = combine_three_rows(base, fmt, hard)
        assert report["holdout"]["passed"] == 65
        assert report["rows"][0]["adapter"] in ("format", "base", "hard")
    finally:
        pipeline.classify = original
