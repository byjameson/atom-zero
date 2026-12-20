"""Hidden tests for calibrate.recommend_threshold bound validation."""
from __future__ import annotations

import csv

import pytest

from atomzero.calibrate import (
    fit_isotonic, main, recommend_threshold)

MAPPING = {"x_thresholds": [0.0, 1.0], "y_thresholds": [0.0, 1.0]}
SCORES = [0.1, 0.9]
LABELS = [0, 1]


@pytest.mark.parametrize("bad", [
    None, "abc", [], -0.1, 1.1, float("nan"), float("inf"),
    float("-inf"), True, False,
])
def test_recommend_threshold_rejects_invalid_target_precision(bad):
    with pytest.raises(ValueError):
        recommend_threshold(
            SCORES, LABELS, MAPPING, target_precision=bad)


@pytest.mark.parametrize("bad", [
    None, "abc", [], -0.1, 1.1, float("nan"), float("inf"),
    float("-inf"), True, False,
])
def test_recommend_threshold_rejects_invalid_min_recall(bad):
    with pytest.raises(ValueError):
        recommend_threshold(SCORES, LABELS, MAPPING, min_recall=bad)


def test_recommend_threshold_rejects_invalid_targets_with_default_mapping():
    with pytest.raises(ValueError):
        recommend_threshold(SCORES, LABELS, target_precision=float("nan"))
    with pytest.raises(ValueError):
        recommend_threshold(SCORES, LABELS, min_recall="abc")


def test_recommend_threshold_accepts_numeric_string_targets():
    expected = recommend_threshold(
        SCORES, LABELS, MAPPING, target_precision=0.9, min_recall=0.0)
    assert recommend_threshold(
        SCORES, LABELS, MAPPING, target_precision="0.9",
        min_recall="0") == expected
    assert expected["threshold"] == (
        recommend_threshold(
            SCORES, LABELS, MAPPING, target_precision=0.9, min_recall=0.0)
    )["threshold"]


def test_control_valid_bounds_and_recommendation_are_unchanged():
    clean = recommend_threshold(
        SCORES, LABELS, MAPPING, target_precision=0.9, min_recall=0.0)
    assert clean["precision"] == 1.0
    assert clean["recall"] == 1.0
    assert clean["matched_target"] is True
    assert recommend_threshold(
        SCORES, LABELS, MAPPING, target_precision=1.0,
        min_recall=1.0)["matched_target"] is True
    assert recommend_threshold(
        SCORES, LABELS, MAPPING, target_precision=0.0,
        min_recall=0.0)["matched_target"] is True


def test_control_clean_separation_distribution_with_default_mapping():
    mapping = fit_isotonic([0.1, 0.9], [0, 1])
    recommended = recommend_threshold(
        [0.1, 0.9], [0, 1], mapping, target_precision=0.9)
    assert recommended["precision"] == 1.0
    assert recommended["recall"] == 1.0
    assert recommended["matched_target"] is True


def test_control_invalid_inputs_and_mapping_validation_still_raise():
    with pytest.raises(ValueError):
        recommend_threshold([0.1], [0, 1], MAPPING, target_precision=0.9)
    with pytest.raises(ValueError):
        recommend_threshold([], [], MAPPING, target_precision=0.9)
    with pytest.raises(ValueError):
        recommend_threshold(SCORES, LABELS, {}, target_precision=0.9)


def test_cli_rejects_non_finite_target_precision_and_min_recall(
        tmp_path):
    data = tmp_path / "cal.csv"
    with data.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["score", "label"])
        writer.writerow(["0.1", "0"])
        writer.writerow(["0.9", "1"])
    out = tmp_path / "out.json"
    with pytest.raises(SystemExit) as excinfo:
        main([str(data), "--out", str(out),
              "--target-precision", "nan"])
    assert excinfo.value.code == 2
    assert not out.exists()
    with pytest.raises(SystemExit) as excinfo:
        main([str(data), "--out", str(out), "--min-recall", "-0.1"])
    assert excinfo.value.code == 2
    assert not out.exists()


def test_control_cli_valid_targets_still_write_calibration(tmp_path):
    data = tmp_path / "cal.csv"
    with data.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["score", "label"])
        writer.writerow(["0.1", "0"])
        writer.writerow(["0.9", "1"])
    out = tmp_path / "out.json"
    assert main([str(data), "--out", str(out),
                 "--target-precision", "0.9", "--json"]) == 0
    assert out.exists()
