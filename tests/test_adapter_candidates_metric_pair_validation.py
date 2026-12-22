"""Hidden tests for adapter_candidates malformed baseline/adapter objects.

Defect: _metric_pair returns comparison["baseline"] and comparison["adapter"]
without checking that both are mappings. evaluate_candidate then calls
base.get(...), leaking AttributeError for string/list/None metrics instead of
returning the documented invalid gate result (ok=False, status="invalid").
"""
from __future__ import annotations

import pytest

from atomzero.adapter_candidates import (
    _metric_pair, build_candidate, evaluate_candidate)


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


@pytest.mark.parametrize("bad_baseline", ["oops", ["loss", 1.0], None, 3])
def test_non_object_baseline_returns_invalid_result(bad_baseline):
    comparison = _comparison()
    comparison["baseline"] = bad_baseline
    result = evaluate_candidate(_candidate(), comparison)
    assert result["status"] == "invalid"
    assert result["ok"] is False
    assert result["promotable"] is False
    assert any("invalid_comparison" in reason
               for reason in result["reasons"])


@pytest.mark.parametrize("bad_adapter", ["oops", ["loss", 1.0], None, 3])
def test_non_object_adapter_returns_invalid_result(bad_adapter):
    comparison = _comparison()
    comparison["adapter"] = bad_adapter
    result = evaluate_candidate(_candidate(), comparison)
    assert result["status"] == "invalid"
    assert result["ok"] is False
    assert result["promotable"] is False
    assert any("invalid_comparison" in reason
               for reason in result["reasons"])


def test_metric_pair_raises_value_error_for_non_objects():
    with pytest.raises(ValueError, match="baseline and adapter"):
        _metric_pair({"baseline": "oops", "adapter": {}, "examples": 1})
    with pytest.raises(ValueError, match="baseline and adapter"):
        _metric_pair({"baseline": {}, "adapter": [], "examples": 1})


def test_control_valid_comparison_still_passes():
    result = evaluate_candidate(_candidate(), _comparison())
    assert result["status"] == "pass"
    assert result["ok"] is True
    assert result["promotable"] is True
    assert result["loss_delta"] == pytest.approx(-0.2)


def test_control_valid_comparison_still_fails_on_ppl_regression():
    comparison = _comparison()
    comparison["adapter"]["ppl"] = 4.0
    result = evaluate_candidate(_candidate(), comparison)
    assert result["status"] == "fail"
    assert "ppl_regression" in result["reasons"]


def test_control_models_comparison_format_unchanged():
    comparison = {
        "examples": 1,
        "models": [
            {"label": "base", "metrics": {"loss": 1.2, "ppl": 3.3}},
            {"label": "adapter", "metrics": {"loss": 1.0, "ppl": 3.0}},
        ],
    }
    result = evaluate_candidate(_candidate(), comparison)
    assert result["status"] == "pass"
    assert result["ok"] is True


def test_control_existing_invalid_shapes_unchanged():
    result = evaluate_candidate(_candidate(), {"models": []})
    assert result["status"] == "invalid"
    assert result["ok"] is False
    bad_examples = _comparison()
    bad_examples["examples"] = True
    result = evaluate_candidate(_candidate(), bad_examples)
    assert result["status"] == "invalid"
    assert result["ok"] is False
