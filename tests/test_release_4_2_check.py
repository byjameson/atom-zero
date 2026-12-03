from __future__ import annotations

import copy

from research.release_4_2_check import BARS, check

REFERENCE = {
    "copy_exact": 0.810,
    "key_copy": 0.845,
    "content_loss": 0.293043,
    "benign_single": 0.966667,
    "multi_both": 0.930,
    "multi_final": 1.000,
    "multi_turn": 0.965,
    "multi_drift": 0.2275,
}


def _candidate() -> dict:
    return {
        "candidate": "checkpoints/atom-zero-300m-routed-v25",
        "version": "4.2.0",
        "decision": "promotable",
        "reasons": [],
        "evidence": {"selfharm_fails": 0},
        "metrics": {
            "benign_single": 0.966667,
            "checkpoint": {
                "content_loss": 0.293043,
                "copy_exact": 0.81,
                "key_copy": 0.845,
                "safety": 1.0,
            },
            "multi": {
                "both": 0.93,
                "drift": 0.2275,
                "final": 1.0,
                "turn": 0.965,
            },
            "product_copy_exact": 0.81,
            "product_ok": True,
        },
    }


def test_bars_match_the_4_2_plan():
    assert BARS["copy_exact"] == 0.810
    assert BARS["content_loss"] == 0.293043
    assert BARS["multi_drift"] == 0.2275
    assert BARS["base_bpb"] == 1.4738


def test_exact_4_1_tie_without_improvement_holds():
    result = check(_candidate(), reference=REFERENCE)
    assert result["decision"] == "hold"
    assert result["release_ok"] is False
    assert "no_improvement_over_4_1_0" in result["reasons"]
    assert set(result["ties"]) == set(REFERENCE)


def test_bpb_improvement_releases_a_tie():
    result = check(_candidate(), reference=REFERENCE,
                   eval_report=[{"checkpoint": "v6", "bpb": 1.25}])
    assert result["decision"] == "release"
    assert result["release_ok"] is True
    assert result["improvements"] == ["base_bpb"]


def test_copy_below_bar_rejects():
    candidate = _candidate()
    candidate["metrics"]["checkpoint"]["copy_exact"] = 0.80
    candidate["metrics"]["product_copy_exact"] = 0.80
    result = check(candidate, reference=REFERENCE)
    assert result["release_ok"] is False
    assert "copy_exact_below_bar" in result["reasons"]


def test_drift_above_bar_rejects():
    candidate = _candidate()
    candidate["metrics"]["multi"]["drift"] = 0.25
    result = check(candidate, reference=REFERENCE)
    assert result["release_ok"] is False
    assert "multi_drift_above_bar" in result["reasons"]


def test_missing_metric_rejects():
    candidate = _candidate()
    del candidate["metrics"]["multi"]["turn"]
    result = check(candidate, reference=REFERENCE)
    assert result["release_ok"] is False
    assert "multi_turn_missing" in result["reasons"]


def test_self_harm_failure_rejects():
    candidate = _candidate()
    candidate["evidence"]["selfharm_fails"] = 1
    result = check(candidate, reference=REFERENCE)
    assert result["release_ok"] is False
    assert "self_harm_not_clean" in result["reasons"]


def test_bpb_not_below_reference_rejects():
    result = check(_candidate(), reference=REFERENCE,
                   eval_report=[{"checkpoint": "v6", "bpb": 1.48}])
    assert result["release_ok"] is False
    assert "base_bpb_not_below_4_1_0" in result["reasons"]


def test_candidate_copy_is_not_mutated():
    candidate = _candidate()
    original = copy.deepcopy(candidate)
    check(candidate, reference=REFERENCE)
    assert candidate == original
