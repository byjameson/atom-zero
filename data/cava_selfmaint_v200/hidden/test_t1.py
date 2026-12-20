"""Hidden tests for calibrate explicit empty/falsy mapping validation (v199 A)."""
from __future__ import annotations

import pytest

from atomzero.calibrate import (
    metrics, recommend_threshold, threshold_report)

SCORES = [0.1, 0.2, 0.8]
LABELS = [0, 0, 1]
MAPPING = {"x_thresholds": [0.0, 1.0], "y_thresholds": [0.0, 1.0]}


def test_explicit_empty_mapping_is_rejected_by_every_public_api():
    with pytest.raises(ValueError, match="mapping"):
        metrics(SCORES, LABELS, {})
    with pytest.raises(ValueError, match="mapping"):
        threshold_report(SCORES, LABELS, {}, 0.5)
    with pytest.raises(ValueError, match="mapping"):
        recommend_threshold(SCORES, LABELS, {}, target_precision=0.9)


@pytest.mark.parametrize("bad", [[], "", 0, set()])
def test_other_falsy_mappings_are_not_silently_replaced_by_a_fit(bad):
    with pytest.raises(ValueError, match="mapping"):
        metrics(SCORES, LABELS, bad)
    with pytest.raises(ValueError, match="mapping"):
        threshold_report(SCORES, LABELS, bad, 0.5)
    with pytest.raises(ValueError, match="mapping"):
        recommend_threshold(SCORES, LABELS, bad, target_precision=0.9)


def test_control_omitted_or_none_mapping_still_fits_a_default_map():
    summary = metrics(SCORES, LABELS)
    assert summary["n"] == 3 and summary["positives"] == 1
    report = threshold_report(SCORES, LABELS, threshold=0.5)
    assert report["threshold"] == 0.5
    recommended = recommend_threshold(
        SCORES, LABELS, target_precision=0.9)
    assert recommended["matched_target"] is True
    assert recommended["precision"] >= 0.9


def test_control_explicit_valid_mapping_still_works():
    summary = metrics(SCORES, LABELS, MAPPING)
    assert summary["n"] == 3
    assert summary["mean_prediction"] == pytest.approx(0.366667, abs=1e-6)
    report = threshold_report(SCORES, LABELS, MAPPING, 0.5)
    assert report["accepted"] == 1
    assert report["precision"] == 1.0
    assert report["threshold"] == 0.5
    recommended = recommend_threshold(
        SCORES, LABELS, MAPPING, target_precision=0.9)
    assert recommended["matched_target"] is True
    assert recommended["accepted"] >= 1


@pytest.mark.parametrize("bad", [
    {"x_thresholds": [0.0, 1.0], "y_thresholds": [0.0]},
    {"x_thresholds": [1.0, 0.0], "y_thresholds": [0.0, 1.0]},
    {"x_thresholds": [0.0, 1.0], "y_thresholds": [1.0, 0.0]},
])
def test_control_malformed_nonempty_mapping_is_still_rejected(bad):
    with pytest.raises(ValueError):
        metrics(SCORES, LABELS, bad)
    with pytest.raises(ValueError):
        threshold_report(SCORES, LABELS, bad, 0.5)
    with pytest.raises(ValueError):
        recommend_threshold(SCORES, LABELS, bad, target_precision=0.9)
