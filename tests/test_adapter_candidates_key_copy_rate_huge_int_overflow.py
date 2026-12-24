"""Hidden audit81 tests: adapter_candidates._key_copy_rate huge int overflow.

Target: atomzero/adapter_candidates.py::_key_copy_rate. float(value) is
unguarded for huge ints, so 10**400 raises OverflowError out of
evaluate_candidate instead of treating the optional key-copy rate as missing
(None). Huge-int rates must return None; normal rates, invalid values and
evaluate_candidate pass/fail behavior stay unchanged.
"""
from __future__ import annotations

from atomzero.adapter_candidates import _key_copy_rate, evaluate_candidate

HUGE = 10 ** 400


def _cand():
    return {
        "candidate_id": "ad-x",
        "metadata": {"candidate_id": "ad-x", "eval_examples": 1},
    }


def _cmp(base_rate, adapter_rate):
    return {
        "examples": 1,
        "baseline": {"loss": 1.2, "ppl": 3.3,
                     "key_copy": {"rate": base_rate}},
        "adapter": {"loss": 1.0, "ppl": 3.0,
                    "key_copy": {"rate": adapter_rate}},
    }


# ---------------------------------------------------------------- defects

def test_defect_nested_huge_rates_return_none():
    assert _key_copy_rate({"key_copy": {"rate": HUGE}}) is None
    assert _key_copy_rate({"key_copy": {"rate": -HUGE}}) is None


def test_defect_flat_huge_rate_returns_none():
    assert _key_copy_rate({"key_copy_rate": HUGE}) is None
    assert _key_copy_rate({"key_copy_rate": -HUGE}) is None


def test_defect_evaluate_candidate_baseline_huge_no_overflow():
    result = evaluate_candidate(_cand(), _cmp(HUGE, 0.9))
    assert result["status"] == "pass"
    assert result["baseline_key_copy_rate"] is None
    assert result["adapter_key_copy_rate"] == 0.9
    assert result["key_copy_delta"] is None


def test_defect_evaluate_candidate_adapter_huge_no_overflow():
    result = evaluate_candidate(_cand(), _cmp(0.8, HUGE))
    assert result["baseline_key_copy_rate"] == 0.8
    assert result["adapter_key_copy_rate"] is None
    assert result["status"] == "pass"


def test_defect_min_key_copy_adapter_huge_fails_missing():
    result = evaluate_candidate(
        _cand(), _cmp(0.8, HUGE), min_key_copy_rate=0.5)
    assert result["status"] == "fail"
    assert "key_copy_missing" in result["reasons"]


def test_defect_min_key_copy_baseline_huge_adapter_ok_passes():
    result = evaluate_candidate(
        _cand(), _cmp(HUGE, 0.9), min_key_copy_rate=0.5)
    assert result["status"] == "pass"
    assert "key_copy_ok" in result["reasons"]


# ---------------------------------------------------------------- controls

def test_control_valid_rates_parsed():
    assert _key_copy_rate({"key_copy": {"rate": 0.5}}) == 0.5
    assert _key_copy_rate({"key_copy_rate": 1}) == 1.0
    assert _key_copy_rate({"key_copy": {"rate": 0}}) == 0.0


def test_control_invalid_rates_return_none():
    for value in (None, True, False, "0.5", -0.1, 1.1,
                  float("nan"), float("inf"), float("-inf"),
                  {"rate": None}):
        assert _key_copy_rate({"key_copy": {"rate": value}}) is None


def test_control_malformed_metrics_return_none():
    for metrics in (None, "oops", [], {}):
        assert _key_copy_rate(metrics) is None


def test_control_valid_evaluate_candidate_pass_fail_unchanged():
    passed = evaluate_candidate(_cand(), _cmp(0.6, 0.8))
    assert passed["status"] == "pass"
    assert passed["baseline_key_copy_rate"] == 0.6
    assert passed["adapter_key_copy_rate"] == 0.8
    failed = evaluate_candidate(
        _cand(), _cmp(0.6, 0.4), min_key_copy_rate=0.5)
    assert failed["status"] == "fail"
    assert "key_copy_low" in failed["reasons"]
