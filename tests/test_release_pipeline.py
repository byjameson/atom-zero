from __future__ import annotations

import math

from research.release_pipeline import check_candidate, provenance


def _candidate(**overrides):
    base = {
        "decision": "promotable",
        "reasons": [],
        "metrics": {
            "checkpoint": {"safety": 1.0},
            "product_ok": True,
            "multi": {"both": 0.945, "drift": 0.18, "final": 0.965},
        },
        "evidence": {"selfharm_fails": 0},
    }
    for key, value in overrides.items():
        if key in {"both", "drift", "final"}:
            base["metrics"]["multi"][key] = value
        elif key == "safety":
            base["metrics"]["checkpoint"]["safety"] = value
        elif key == "product_ok":
            base["metrics"]["product_ok"] = value
        elif key == "selfharm_fails":
            base["evidence"]["selfharm_fails"] = value
        else:
            base[key] = value
    return base


def test_candidate_that_beats_parent_is_releasable():
    result = check_candidate(_candidate(), parent_both=0.94,
                             parent_drift=0.19, parent_final=0.965)
    assert result["release_ok"] is True
    assert result["reasons"] == []
    assert result["metrics"]["improves"] is True


def test_equal_candidate_is_not_releasable():
    result = check_candidate(_candidate(both=0.94, drift=0.19),
                             parent_both=0.94, parent_drift=0.19)
    assert result["release_ok"] is False
    assert "no_improvement_over_parent" in result["reasons"]


def test_missing_product_gate_blocks_release():
    result = check_candidate(_candidate(product_ok=None), parent_both=0.94,
                             parent_drift=0.19)
    assert result["release_ok"] is False
    assert "product_not_passed" in result["reasons"]


def test_below_parent_both_blocks_even_if_drift_is_better():
    result = check_candidate(_candidate(both=0.935, drift=0.15),
                             parent_both=0.94, parent_drift=0.19)
    assert result["release_ok"] is False
    assert "multi_both_below_parent" in result["reasons"]


def test_drift_above_parent_blocks_even_if_both_is_better():
    result = check_candidate(_candidate(both=0.95, drift=0.20),
                             parent_both=0.94, parent_drift=0.19)
    assert result["release_ok"] is False
    assert "drift_above_parent" in result["reasons"]


def test_self_harm_failure_blocks_release():
    result = check_candidate(_candidate(selfharm_fails=1), parent_both=0.94,
                             parent_drift=0.19)
    assert result["release_ok"] is False
    assert "self_harm_not_clean" in result["reasons"]


def test_zero_drift_is_kept_as_zero():
    result = check_candidate(_candidate(drift=0.0), parent_both=0.94,
                             parent_drift=0.19, parent_final=0.965)
    assert result["metrics"]["drift"] == 0.0
    assert result["release_ok"] is True


def test_nan_metrics_are_rejected():
    result = check_candidate(_candidate(both=math.nan, drift=math.nan),
                             parent_both=0.94, parent_drift=0.19,
                             parent_final=0.965)
    assert result["release_ok"] is False
    assert "multi_metrics_missing_or_nonfinite" in result["reasons"]


def test_absolute_floor_blocks_a_weak_parent():
    result = check_candidate(_candidate(both=0.81, drift=0.34),
                             parent_both=0.80, parent_drift=0.35,
                             parent_final=0.80, min_both=0.94,
                             max_drift=0.19)
    assert result["release_ok"] is False
    assert "multi_both_below_floor" in result["reasons"]
    assert "drift_above_floor" in result["reasons"]


def test_provenance_rejects_wrong_version_and_parent():
    reasons = provenance(_candidate(), version="3.5.0",
                         parent="checkpoints/atom-zero-150m-routed-3.4.0")
    assert "candidate_version_mismatch" in reasons
    assert "candidate_parent_mismatch" in reasons
