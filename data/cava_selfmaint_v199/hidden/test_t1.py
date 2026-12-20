"""Hidden tests for calibrate threshold_report rounded-threshold consistency (v199 B)."""
from __future__ import annotations

from atomzero.calibrate import (
    fit_isotonic, predict, recommend_threshold, threshold_report)

MAPPING = {"x_thresholds": [0.0, 1.0], "y_thresholds": [0.0, 1.0]}
LEVEL_SCORES = [0.1] * 25 + [0.5] * 9 + [0.9] * 1
LEVEL_LABELS = [1] * 22 + [0] * 3 + [1] * 8 + [0] * 1 + [1]


def test_threshold_report_returns_the_exact_threshold_it_evaluated():
    mapping = {"x_thresholds": [0.0, 1.0],
               "y_thresholds": [0.0, 2.0 / 3.0]}
    scores = [0.0, 1.0]
    labels = [0, 1]
    report = threshold_report(scores, labels, mapping, 2.0 / 3.0)
    assert report["accepted"] == 1
    assert report["true_positive"] == 1
    assert report["threshold"] == 2.0 / 3.0
    reapplied = [
        label for score, label in zip(scores, labels)
        if predict(mapping, score) >= report["threshold"]
    ]
    assert len(reapplied) == report["accepted"] == 1


def test_threshold_report_exact_at_eight_ninths_mapping_level():
    mapping = fit_isotonic(LEVEL_SCORES, LEVEL_LABELS)
    report = threshold_report(LEVEL_SCORES, LEVEL_LABELS, mapping, 8.0 / 9.0)
    assert report["threshold"] == 8.0 / 9.0
    assert report["accepted"] == 10
    assert report["true_positive"] == 9
    assert report["precision"] == 0.9
    assert report["recall"] == 0.2903
    applied = sum(
        1 for score in LEVEL_SCORES
        if predict(mapping, score) >= report["threshold"])
    assert applied == report["accepted"]


def test_recommended_threshold_reapplies_to_the_reported_accept_count():
    mapping = fit_isotonic(LEVEL_SCORES, LEVEL_LABELS)
    recommended = recommend_threshold(
        LEVEL_SCORES, LEVEL_LABELS, mapping, target_precision=0.9)
    assert recommended["matched_target"] is True
    assert recommended["threshold"] == 8.0 / 9.0
    assert recommended["accepted"] == 10
    assert recommended["precision"] == 0.9
    assert recommended["recall"] == 0.2903
    applied = sum(
        1 for score in LEVEL_SCORES
        if predict(mapping, score) >= recommended["threshold"])
    assert applied == recommended["accepted"]


def test_control_simple_half_threshold_report_is_unchanged():
    report = threshold_report([0.1, 0.9], [0, 1], MAPPING, 0.5)
    assert report == {
        "threshold": 0.5,
        "accepted": 1,
        "true_positive": 1,
        "precision": 1.0,
        "recall": 1.0,
    }


def test_control_clean_separation_recommendation_stays_consistent():
    mapping = fit_isotonic([0.1, 0.9], [0, 1])
    recommended = recommend_threshold(
        [0.1, 0.9], [0, 1], mapping, target_precision=0.9)
    assert recommended["matched_target"] is True
    assert recommended["precision"] == 1.0
    assert recommended["recall"] == 1.0
    applied = sum(
        1 for score in [0.1, 0.9]
        if predict(mapping, score) >= recommended["threshold"])
    assert applied == recommended["accepted"]
