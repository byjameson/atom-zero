"""Hidden tests for calibrate.threshold_report boolean threshold rejection.

Defect: threshold_report converts its threshold with float(), so Python bools
are silently accepted as 1.0 and 0.0. recommend_threshold already rejects bool
bounds explicitly; threshold_report must reject bool thresholds as invalid
instead of treating them as numeric thresholds.
"""
from __future__ import annotations

import pytest

from atomzero.calibrate import fit_isotonic, recommend_threshold, threshold_report

MAPPING = {"x_thresholds": [0.0, 1.0], "y_thresholds": [0.0, 1.0]}
SCORES = [0.1, 0.9]
LABELS = [0, 1]


def test_true_threshold_is_rejected():
    with pytest.raises(ValueError):
        threshold_report(SCORES, LABELS, MAPPING, True)


def test_false_threshold_is_rejected():
    with pytest.raises(ValueError):
        threshold_report(SCORES, LABELS, MAPPING, False)


def test_bool_threshold_is_rejected_with_default_mapping():
    with pytest.raises(ValueError):
        threshold_report(SCORES, LABELS, threshold=True)
    with pytest.raises(ValueError):
        threshold_report(SCORES, LABELS, threshold=False)


def test_bool_threshold_is_rejected_with_fitted_mapping():
    mapping = fit_isotonic(SCORES, LABELS)
    with pytest.raises(ValueError):
        threshold_report(SCORES, LABELS, mapping, True)
    with pytest.raises(ValueError):
        threshold_report(SCORES, LABELS, mapping, False)


def test_control_valid_numeric_thresholds_still_work():
    for value in (0, 0.0, 0.5, 1, 1.0, "0.5"):
        report = threshold_report(SCORES, LABELS, MAPPING, value)
        assert report["threshold"] == float(value)


def test_control_exact_report_result_is_unchanged():
    report = threshold_report(SCORES, LABELS, MAPPING, 0.5)
    assert report == {
        "threshold": 0.5,
        "accepted": 1,
        "true_positive": 1,
        "precision": 1.0,
        "recall": 1.0,
    }


@pytest.mark.parametrize("bad", [-0.1, 1.1, float("nan"), float("inf"),
                                 "abc", None, [], {}])
def test_control_invalid_non_bool_thresholds_are_still_rejected(bad):
    with pytest.raises(ValueError):
        threshold_report(SCORES, LABELS, MAPPING, bad)


def test_control_recommend_threshold_bool_bounds_are_still_rejected():
    with pytest.raises(ValueError):
        recommend_threshold(
            SCORES, LABELS, MAPPING, target_precision=True)
    with pytest.raises(ValueError):
        recommend_threshold(
            SCORES, LABELS, MAPPING, min_recall=False)
