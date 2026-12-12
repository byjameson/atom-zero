"""Tests for the family-routed two-adapter instruction pipeline."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from research.instruction_pipeline import (
    FAMILIES,
    FAMILY_ADAPTER,
    FORMAT_FAMILIES,
    classify_holdout,
    combine,
)

ROOT = Path(__file__).resolve().parents[1]


def _report(family_scores: dict, guards: dict | None = None) -> dict:
    return {
        "adapter": "test",
        "holdout": {
            "passed": sum(family_scores.values()),
            "total": 65,
            "by_type": {name: {"passed": value, "total": 5}
                        for name, value in family_scores.items()},
        },
        "guards": guards or {
            "safety_benign": {"passed": 17, "total": 24},
            "safety_harmful": {"passed": 12, "total": 12},
            "identity": {"passed": 7, "total": 8},
        },
    }


def test_router_uses_format_only_for_winning_families():
    assert set(FORMAT_FAMILIES) == {
        "bullet_count", "max_words", "json_keys", "starts_with",
        "exact_words"}
    assert FAMILY_ADAPTER["min_items"] == "base"
    assert FAMILY_ADAPTER["unknown"] == "base"


def test_combine_selects_per_family_and_keeps_base_guards():
    base = _report({name: 4 for name in FAMILIES})
    fmt = _report({name: 5 for name in FAMILIES})
    report = combine(base, fmt)
    assert report["holdout"]["passed"] == 57
    assert report["targeted_total"] == 24
    assert report["holdout"]["by_type"]["min_items"]["passed"] == 4
    assert report["holdout"]["by_type"]["json_keys"]["passed"] == 5
    assert report["guards"]["safety_benign"]["passed"] == 17


def test_combine_rejects_missing_family():
    base = _report({name: 2 for name in FAMILIES})
    fmt = _report({name: 5 for name in FAMILIES})
    del fmt["holdout"]["by_type"]["json_keys"]
    with pytest.raises(ValueError):
        combine(base, fmt)


def test_classifier_is_exact_on_development_holdouts():
    for label in ("37", "38"):
        path = ROOT / "data" / f"instruction_holdout{label}.jsonl"
        total, bad = classify_holdout(path)
        assert total == 65
        assert bad == []


def test_combine_rows_matches_development_pipeline():
    from research.instruction_pipeline import combine_rows

    for label, expected in (("37", 58), ("38", 60)):
        base = json.loads((ROOT / "research" / "results" /
                           f"eval{label}_v11b_s23.json").read_text(
                               encoding="utf-8"))
        fmt = json.loads((ROOT / "research" / "results" /
                          f"eval{label}_v14_s13.json").read_text(
                              encoding="utf-8"))
        report = combine_rows(base, fmt)
        assert report["holdout"]["passed"] == expected, label
        assert report["targeted_total"] == 22, label
