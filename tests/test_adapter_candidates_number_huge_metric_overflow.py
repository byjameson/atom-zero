"""Hidden audit73 tests: adapter_candidates._number huge-int metric overflow.

Target: atomzero/adapter_candidates.py::_number(). A huge integer metric
(e.g. 10**400) passes the (int, float) type guard, then float(value) raises an
uncaught OverflowError that escapes evaluate_candidate's documented
status="invalid" result. Huge positive/negative ints must be rejected through
ValueError with the existing "must be finite and non-negative" message, so
evaluate_candidate returns the documented invalid block. Normal numbers,
finite/infinite/nan/bool/type rejections and valid comparisons stay unchanged.
CPU-only deterministic.
"""
from __future__ import annotations

import pytest

from atomzero.adapter_candidates import EVAL_METHOD, _number, evaluate_candidate

HUGE = 10 ** 400


def _candidate():
    return {
        "candidate_id": "ad-test",
        "metadata": {"candidate_id": "ad-test", "eval_examples": 1},
    }


def _comparison():
    return {
        "examples": 1,
        "baseline": {"loss": 1.2, "ppl": 3.3},
        "adapter": {"loss": 1.0, "ppl": 3.0},
    }


def _assert_invalid(result, metric_name):
    assert result["status"] == "invalid"
    assert result["ok"] is False
    assert result["promotable"] is False
    assert result["auto_apply"] is False
    assert result["weights_changed"] is False
    assert result["requires_training"] is True
    assert result["method"] == EVAL_METHOD
    assert result["candidate_id"] == "ad-test"
    reasons = result["reasons"]
    assert len(reasons) == 1
    assert reasons[0].startswith("invalid_comparison:")
    assert metric_name in reasons[0]
    assert "finite and non-negative" in reasons[0]


# ---------------------------------------------------------------- defects

def test_defect_number_huge_positive_int_raises_value_error():
    with pytest.raises(ValueError, match="loss"):
        _number(HUGE, "loss")


def test_defect_number_huge_negative_int_raises_value_error():
    with pytest.raises(ValueError, match="finite and non-negative"):
        _number(-HUGE, "ppl")


def test_defect_evaluate_baseline_loss_huge_int_returns_invalid():
    comparison = _comparison()
    comparison["baseline"]["loss"] = HUGE
    _assert_invalid(evaluate_candidate(_candidate(), comparison),
                    "baseline.loss")


def test_defect_evaluate_adapter_loss_huge_int_returns_invalid():
    comparison = _comparison()
    comparison["adapter"]["loss"] = -HUGE
    _assert_invalid(evaluate_candidate(_candidate(), comparison),
                    "adapter.loss")


def test_defect_evaluate_baseline_ppl_huge_int_returns_invalid():
    comparison = _comparison()
    comparison["baseline"]["ppl"] = HUGE
    _assert_invalid(evaluate_candidate(_candidate(), comparison),
                    "baseline.ppl")


def test_defect_evaluate_adapter_ppl_huge_int_returns_invalid():
    comparison = _comparison()
    comparison["adapter"]["ppl"] = HUGE
    _assert_invalid(evaluate_candidate(_candidate(), comparison),
                    "adapter.ppl")


def test_defect_models_format_huge_int_metric_returns_invalid():
    comparison = {
        "examples": 1,
        "models": [
            {"label": "base", "metrics": {"loss": HUGE, "ppl": 3.3}},
            {"label": "adapter", "metrics": {"loss": 1.0, "ppl": 3.0}},
        ],
    }
    result = evaluate_candidate(_candidate(), comparison)
    assert result["status"] == "invalid"
    assert result["ok"] is False
    assert result["promotable"] is False
    reasons = result["reasons"]
    assert len(reasons) == 1 and reasons[0].startswith("invalid_comparison:")
    assert "loss" in reasons[0] and "finite and non-negative" in reasons[0]


# ---------------------------------------------------------------- controls

def test_control_number_normal_values_unchanged():
    assert _number(3, "x") == 3.0
    assert _number(2.5, "x") == 2.5
    assert _number(0, "x") == 0.0
    assert _number(10 ** 308, "x") == pytest.approx(1e308)


def test_control_number_invalid_types_and_nonfinite_unchanged():
    for bad in (True, False, "1.0", None, [1.0]):
        with pytest.raises(ValueError, match="must be a number"):
            _number(bad, "loss")
    for bad in (-1.0, float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError, match="finite and non-negative"):
            _number(bad, "loss")


def test_control_valid_comparison_still_passes():
    result = evaluate_candidate(_candidate(), _comparison())
    assert result["status"] == "pass"
    assert result["ok"] is True
    assert result["promotable"] is True
    assert result["loss_delta"] == pytest.approx(-0.2)
    assert result["ppl_ratio"] == pytest.approx(3.0 / 3.3, abs=1e-6)
    assert result["auto_apply"] is False
    assert result["weights_changed"] is False


def test_control_existing_ppl_regression_still_fails():
    comparison = _comparison()
    comparison["adapter"]["ppl"] = 4.0
    result = evaluate_candidate(_candidate(), comparison)
    assert result["status"] == "fail"
    assert "ppl_regression" in result["reasons"]


def test_control_existing_range_errors_still_invalid():
    comparison = _comparison()
    comparison["baseline"]["loss"] = float("inf")
    result = evaluate_candidate(_candidate(), comparison)
    assert result["status"] == "invalid"
    assert any("baseline.loss" in reason for reason in result["reasons"])
    comparison = _comparison()
    comparison["adapter"]["ppl"] = 3.0
    comparison["baseline"] = {"loss": 1.2, "ppl": -3.3}
    result = evaluate_candidate(_candidate(), comparison)
    assert result["status"] == "invalid"
    assert any("baseline.ppl" in reason for reason in result["reasons"])
