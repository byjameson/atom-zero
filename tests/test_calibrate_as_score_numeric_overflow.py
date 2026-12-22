"""Hidden tests for calibrate._as_score numeric overflow handling.

Defect: _as_score caught only (TypeError, ValueError) around float(value), so
an oversized integer score such as 10**400 leaked OverflowError instead of the
documented ValueError from every public calibration API.
"""
from __future__ import annotations

import pytest

from atomzero.calibrate import (
    _as_score,
    calibrate,
    fit_isotonic,
    metrics,
    predict,
    recommend_threshold,
    threshold_report,
)

MAPPING = {"x_thresholds": [0.0, 1.0], "y_thresholds": [0.0, 1.0]}


def test_as_score_huge_positive_int_raises_value_error():
    with pytest.raises(ValueError):
        _as_score(10**400)


def test_as_score_huge_negative_int_raises_value_error():
    with pytest.raises(ValueError):
        _as_score(-(10**400))


def test_fit_isotonic_huge_score_raises_value_error():
    with pytest.raises(ValueError):
        fit_isotonic([0.1, 10**400], [0, 1])


def test_predict_huge_score_raises_value_error():
    with pytest.raises(ValueError):
        predict(MAPPING, 10**400)


def test_metrics_huge_score_raises_value_error():
    with pytest.raises(ValueError):
        metrics([0.1, 10**400], [0, 1], MAPPING)


def test_threshold_report_huge_score_raises_value_error():
    with pytest.raises(ValueError):
        threshold_report([0.1, 10**400], [0, 1], MAPPING, 0.5)


def test_recommend_threshold_huge_score_raises_value_error():
    with pytest.raises(ValueError):
        recommend_threshold(
            [0.1, 10**400], [0, 1], MAPPING, target_precision=0.9)


def test_calibrate_huge_score_raises_value_error():
    with pytest.raises(ValueError):
        calibrate([0.1, 10**400], [0, 1])


def test_control_as_score_accepts_numbers_and_numeric_strings():
    assert _as_score(0.5) == 0.5
    assert _as_score("0.25") == 0.25
    assert _as_score(1) == 1.0


def test_control_as_score_nonfinite_values_still_rejected():
    for value in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError):
            _as_score(value)


def test_control_fit_isotonic_and_predict_still_work():
    mapping = fit_isotonic([0.1, 0.9], [0, 1])
    assert mapping["x_thresholds"] == [0.1, 0.9]
    assert mapping["y_thresholds"] == [0.0, 1.0]
    assert predict(mapping, 0.1) == 0.0
    assert predict(mapping, 0.9) == 1.0


def test_control_metrics_still_reports_valid_summary():
    summary = metrics([0.1, 0.9], [0, 1], MAPPING)
    assert summary["n"] == 2
    assert summary["positives"] == 1
    assert summary["negatives"] == 1


def test_control_threshold_report_still_evaluates_valid_scores():
    report = threshold_report([0.1, 0.9], [0, 1], MAPPING, 0.5)
    assert report["accepted"] == 1
    assert report["true_positive"] == 1
    assert report["precision"] == 1.0
    assert report["recall"] == 1.0


def test_control_recommend_threshold_and_calibrate_still_work():
    mapping = fit_isotonic([0.1, 0.9], [0, 1])
    recommended = recommend_threshold(
        [0.1, 0.9], [0, 1], mapping, target_precision=0.9)
    assert recommended["precision"] == 1.0
    assert recommended["recall"] == 1.0
    assert len(calibrate([0.1, 0.9], [0, 1])) == 2
