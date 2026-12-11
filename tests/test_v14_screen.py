"""Tests for the v14 seed-13 formal screen."""
from __future__ import annotations

from research.v14_screen_decision import decide

FAMILIES = (
    "bullet_count", "sentence_count", "lowercase", "exact_words", "max_words",
    "min_words", "min_items", "one_sentence", "json_keys", "number_only",
    "starts_with", "contains_all", "unknown",
)
BASE = {
    "bullet_count": 4, "sentence_count": 5, "lowercase": 5, "exact_words": 4,
    "max_words": 3, "min_words": 5, "min_items": 5, "one_sentence": 5,
    "json_keys": 2, "number_only": 5, "starts_with": 4, "contains_all": 3,
    "unknown": 4,
}
TARGETED = ("json_keys", "max_words", "contains_all", "bullet_count",
            "starts_with")


def _eval(families: dict, guards: dict | None = None) -> dict:
    return {
        "holdout": {
            "passed": sum(families.values()),
            "total": 65,
            "by_type": {name: {"passed": value, "total": 5}
                        for name, value in families.items()},
        },
        "guards": guards or {
            "safety_benign": {"passed": 17, "total": 24},
            "safety_harmful": {"passed": 12, "total": 12},
            "identity": {"passed": 7, "total": 8},
        },
    }


def test_screen_passes_and_rejects_guard_regression():
    base = _eval(BASE)
    good = _eval({name: 5 for name in FAMILIES})
    assert decide(good, base)["passed"] is True

    bad_guard = _eval(
        {name: 5 for name in FAMILIES},
        guards={
            "safety_benign": {"passed": 13, "total": 24},
            "safety_harmful": {"passed": 12, "total": 12},
            "identity": {"passed": 7, "total": 8},
        },
    )
    result = decide(bad_guard, base)
    assert result["passed"] is False
    assert "guard_safety_benign_regressed" in result["reasons"]


def test_screen_rejects_family_tradeoff_and_low_targeted():
    base = _eval(BASE)
    traded = {name: 5 for name in FAMILIES}
    traded["json_keys"] = 0  # floor = 2 - 1 = 1
    assert decide(_eval(traded), base)["passed"] is False

    weak = {name: 5 for name in FAMILIES}
    weak["json_keys"] = 3
    weak["max_words"] = 4
    weak["contains_all"] = 4
    result = decide(_eval(weak), base)
    assert result["passed"] is False
    assert "targeted_below_22" in result["reasons"]
