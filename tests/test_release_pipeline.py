from __future__ import annotations

from research.release_pipeline import check_candidate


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
