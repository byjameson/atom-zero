"""Hidden audit76 tests: adapter_candidates._exact_match_rate huge-int overflow.

Target: atomzero/adapter_candidates.py::_exact_match_rate(). float(value) is
unguarded; a huge JSON integer (10**400) raises OverflowError escaping
evaluate_candidate instead of returning None for an unusable optional rate.
Huge integer exact_match values must be treated as missing/None without
OverflowError; valid rates, threshold behavior and normal comparisons stay
unchanged. CPU-only deterministic.
"""
from __future__ import annotations

import pytest

from atomzero.adapter_candidates import _exact_match_rate, evaluate_candidate

HUGE = 10 ** 400


def _candidate():
    return {
        "candidate_id": "ad-test",
        "metadata": {"candidate_id": "ad-test", "eval_examples": 1},
    }


def _comparison():
    return {
        "examples": 1,
        "baseline": {"loss": 1.2, "ppl": 3.3, "exact_match": 0.5},
        "adapter": {"loss": 1.0, "ppl": 3.0, "exact_match": 0.9},
    }


# ---------------------------------------------------------------- defects

def test_defect_exact_match_rate_huge_int_returns_none():
    assert _exact_match_rate({"exact_match": HUGE}) is None
    assert _exact_match_rate({"exact_match": -HUGE}) is None


def test_defect_exact_match_rate_dict_huge_int_returns_none():
    assert _exact_match_rate({"exact_match": {"rate": HUGE}}) is None
    assert _exact_match_rate({"exact_match": {"rate": -HUGE}}) is None


def test_defect_evaluate_baseline_huge_exact_match_no_overflow():
    comparison = _comparison()
    comparison["baseline"]["exact_match"] = {"rate": HUGE}
    result = evaluate_candidate(_candidate(), comparison)
    assert result["status"] == "pass"
    assert result["ok"] is True
    assert result["baseline_exact_match"] is None
    assert result["adapter_exact_match"] == pytest.approx(0.9)


def test_defect_evaluate_adapter_huge_exact_match_no_overflow():
    comparison = _comparison()
    comparison["adapter"]["exact_match"] = {"rate": HUGE}
    result = evaluate_candidate(_candidate(), comparison)
    assert result["status"] == "pass"
    assert result["ok"] is True
    assert result["adapter_exact_match"] is None
    assert result["baseline_exact_match"] == pytest.approx(0.5)


def test_defect_evaluate_models_format_huge_exact_match_no_overflow():
    comparison = {
        "examples": 1,
        "models": [
            {"label": "base",
             "metrics": {"loss": 1.2, "ppl": 3.3, "exact_match": HUGE}},
            {"label": "adapter",
             "metrics": {"loss": 1.0, "ppl": 3.0, "exact_match": 0.9}},
        ],
    }
    result = evaluate_candidate(_candidate(), comparison)
    assert result["status"] == "pass"
    assert result["baseline_exact_match"] is None
    assert result["adapter_exact_match"] == pytest.approx(0.9)


def test_defect_min_exact_match_treats_huge_as_missing():
    comparison = _comparison()
    comparison["baseline"]["exact_match"] = HUGE
    comparison["adapter"]["exact_match"] = {"rate": 0.95}
    result = evaluate_candidate(
        _candidate(), comparison, min_exact_match=0.9)
    assert result["status"] == "pass"
    assert result["ok"] is True
    assert "exact_match_ok" in result["reasons"]
    assert "exact_match_missing" not in result["reasons"]


# ---------------------------------------------------------------- controls

def test_control_valid_exact_match_rates_unchanged():
    assert _exact_match_rate({"exact_match": 0.5}) == pytest.approx(0.5)
    assert _exact_match_rate({"exact_match": {"rate": 0.8}}) == pytest.approx(
        0.8)
    assert _exact_match_rate({"exact_match": 1}) == 1.0
    assert _exact_match_rate({"exact_match": 0}) == 0.0
    comparison = _comparison()
    comparison["adapter"]["exact_match"] = 0.8
    low = evaluate_candidate(_candidate(), comparison, min_exact_match=0.9)
    assert "exact_match_low" in low["reasons"]
    assert low["status"] == "fail"
    comparison["adapter"]["exact_match"] = 0.95
    high = evaluate_candidate(_candidate(), comparison, min_exact_match=0.9)
    assert high["status"] == "pass"
    assert "exact_match_ok" in high["reasons"]


def test_control_invalid_exact_match_values_return_none():
    for value in (None, True, False, "0.5", -0.1, 1.1, float("nan"),
                  float("inf"), float("-inf"), {"rate": None}):
        assert _exact_match_rate({"exact_match": value}) is None
    assert _exact_match_rate({}) is None


def test_control_malformed_metrics_return_none():
    assert _exact_match_rate(None) is None
    assert _exact_match_rate("oops") is None
    assert _exact_match_rate([]) is None


def test_control_valid_comparison_without_exact_match_unchanged():
    comparison = _comparison()
    del comparison["baseline"]["exact_match"]
    del comparison["adapter"]["exact_match"]
    result = evaluate_candidate(_candidate(), comparison)
    assert result["status"] == "pass"
    assert result["ok"] is True
    assert result["baseline_exact_match"] is None
    assert result["adapter_exact_match"] is None
