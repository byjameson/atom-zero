"""Hidden tests for drift.compare_profiles huge integer metric handling."""
from __future__ import annotations

import json

import pytest

from atomzero.drift import compare_profiles
from atomzero.drift import main as drift_main


def _write(tmp_path, name: str, payload: dict):
    path = tmp_path / name
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_huge_integer_baseline_brier_is_value_error():
    with pytest.raises(ValueError, match="finite"):
        compare_profiles(
            {"brier": 10**400, "ece": 0.1},
            {"brier": 0.2, "ece": 0.1})


def test_huge_integer_current_ece_is_value_error():
    with pytest.raises(ValueError, match="finite"):
        compare_profiles(
            {"brier": 0.2, "ece": 0.1},
            {"brier": 0.2, "ece": 10**400})


def test_huge_negative_integer_brier_is_value_error():
    with pytest.raises(ValueError, match="finite"):
        compare_profiles(
            {"brier": -(10**400), "ece": 0.1},
            {"brier": 0.2, "ece": 0.1})


def test_huge_integer_policy_metric_is_value_error():
    with pytest.raises(ValueError, match="finite"):
        compare_profiles(
            {"brier": 0.2, "ece": 0.1, "answerable_coverage": 10**400},
            {"brier": 0.2, "ece": 0.1, "answerable_coverage": 0.8})


def test_huge_integer_threshold_difference_is_value_error():
    with pytest.raises(ValueError, match="finite"):
        compare_profiles(
            {"brier": 0.2, "ece": 0.1, "threshold": 10**400},
            {"brier": 0.2, "ece": 0.1, "threshold": 0.5})


def test_cli_huge_integer_profile_is_input_error(tmp_path, capsys):
    baseline = _write(
        tmp_path, "baseline.json",
        {"brier": 10**400, "ece": 0.1})
    current = _write(
        tmp_path, "current.json",
        {"brier": 0.2, "ece": 0.1})
    code = drift_main([
        "--baseline", str(baseline), "--profile", str(current), "--json"])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert "input error" in captured.err
    assert "finite" in captured.err


def test_control_stable_profiles_compare_ok():
    report = compare_profiles(
        {"brier": 0.2, "ece": 0.1},
        {"brier": 0.2, "ece": 0.1})
    assert report["status"] == "stable"
    assert report["ok"] is True
    assert report["delta"]["brier"] == 0.0
    assert report["delta"]["ece"] == 0.0


def test_control_brier_increase_alert_still_works():
    report = compare_profiles(
        {"brier": 0.2, "ece": 0.1},
        {"brier": 0.3, "ece": 0.1})
    assert report["status"] == "drifted"
    assert report["ok"] is False
    assert "brier_increased" in report["alerts"]


def test_control_non_finite_float_metrics_still_rejected():
    for bad in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError):
            compare_profiles(
                {"brier": bad, "ece": 0.1},
                {"brier": 0.2, "ece": 0.1})


def test_control_huge_sample_size_still_allowed():
    report = compare_profiles(
        {"brier": 0.2, "ece": 0.1, "n": 10**400},
        {"brier": 0.2, "ece": 0.1, "n": 10**400})
    assert report["status"] == "stable"
    assert report["baseline"]["n"] == 10**400
    assert report["current"]["n"] == 10**400


def test_control_missing_policy_metrics_still_allowed():
    report = compare_profiles(
        {"brier": 0.2, "ece": 0.1},
        {"brier": 0.2, "ece": 0.1})
    assert report["policy"]["delta"]["refusal_recall"] is None
    assert not any(
        alert.endswith("_decreased") for alert in report["alerts"])


def test_control_cli_normal_identical_profiles_exit_zero(tmp_path, capsys):
    baseline = _write(
        tmp_path, "baseline.json", {"brier": 0.2, "ece": 0.1})
    current = _write(
        tmp_path, "current.json", {"brier": 0.2, "ece": 0.1})
    code = drift_main([
        "--baseline", str(baseline), "--profile", str(current), "--json"])
    captured = capsys.readouterr()
    assert code == 0
    payload = json.loads(captured.out)
    assert payload["status"] == "stable"
    assert captured.err == ""
