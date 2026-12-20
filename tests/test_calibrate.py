import json

import pytest

from atomzero.calibrate import (
    calibrate, calibrate_file, fit_isotonic, load_csv, predict,
    recommend_threshold)
from atomzero.citation_gate import CitationGate


def test_isotonic_map_is_monotonic():
    scores = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6]
    labels = [0, 1, 0, 0, 1, 1]
    mapping = fit_isotonic(scores, labels)
    assert mapping["x_thresholds"] == sorted(mapping["x_thresholds"])
    assert mapping["y_thresholds"] == sorted(mapping["y_thresholds"])
    assert all(0.0 <= value <= 1.0
               for value in mapping["y_thresholds"])


def test_duplicate_scores_are_pooled():
    mapping = fit_isotonic(
        [0.2, 0.2, 0.8, 0.8], [0, 1, 0, 1])
    assert mapping["x_thresholds"] == [0.2, 0.8]
    assert mapping["y_thresholds"] == [0.5, 0.5]


def test_calibration_recommends_a_threshold():
    scores = [0.1, 0.2, 0.3, 0.7, 0.8, 0.9]
    labels = [0, 0, 0, 1, 1, 1]
    mapping = fit_isotonic(scores, labels)
    report = recommend_threshold(
        scores, labels, mapping, target_precision=0.9)
    assert report["precision"] >= 0.9
    assert report["recall"] > 0
    gate = CitationGate(
        threshold=report["threshold"], calibration=mapping)
    assert gate.probability(0.8) >= report["threshold"]
    assert gate.probability(0.1) < report["threshold"]


def test_csv_round_trip_and_gate_map(tmp_path):
    source = tmp_path / "citations.csv"
    source.write_text(
        "score,label\n0.1,0\n0.2,0\n0.3,0\n0.7,1\n0.8,1\n0.9,1\n",
        encoding="utf-8")
    scores, labels = load_csv(source)
    assert len(scores) == 6 and sum(labels) == 3
    result = calibrate_file(source, target_precision=0.9)
    assert result["isotonic"]["x_thresholds"] == sorted(
        result["isotonic"]["x_thresholds"])
    assert result["threshold"] > 0
    gate = CitationGate(
        threshold=result["threshold"],
        calibration=result["isotonic"])
    assert gate.probability(0.9) >= result["threshold"]
    output = tmp_path / "calibration.json"
    output.write_text(json.dumps(result), encoding="utf-8")
    loaded = json.loads(output.read_text(encoding="utf-8"))
    assert loaded["isotonic"] == result["isotonic"]


def test_calibration_rejects_bad_input(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("score,label\n0.4,maybe\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_csv(bad)
    with pytest.raises(ValueError):
        fit_isotonic([0.2], [1])


def test_predict_rejects_non_finite_scores():
    from atomzero.calibrate import fit_isotonic, predict

    mapping = fit_isotonic([0.0, 1.0], [0, 1])
    for value in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError):
            predict(mapping, value)


def test_predict_still_interpolates_finite_scores():
    from atomzero.calibrate import fit_isotonic, predict

    mapping = fit_isotonic([0.0, 1.0], [0, 1])
    assert predict(mapping, 0.0) == 0.0
    assert predict(mapping, 1.0) == 1.0


def test_fit_isotonic_accepts_numpy_arrays():
    import numpy as np

    from atomzero.calibrate import calibrate, fit_isotonic

    scores = np.array([0.1, 0.2, 0.3])
    labels = np.array([0, 0, 1])
    mapping = fit_isotonic(scores, labels)
    assert mapping["x_thresholds"] == [0.1, 0.2, 0.3]
    assert len(mapping["y_thresholds"]) == 3
    assert len(calibrate(scores, labels)) == 3


def test_fit_isotonic_rejects_empty_input():
    from atomzero.calibrate import fit_isotonic

    with pytest.raises(ValueError):
        fit_isotonic([], [])


def test_recommend_threshold_finds_the_exact_mapping_level():
    from atomzero.calibrate import (
        fit_isotonic, recommend_threshold, threshold_report)

    scores = [0.1] * 25 + [0.5] * 9 + [0.9] * 1
    labels = [1] * 22 + [0] * 3 + [1] * 8 + [0] * 1 + [1]
    mapping = fit_isotonic(scores, labels)
    recommended = recommend_threshold(scores, labels, mapping,
                                      target_precision=0.9)
    assert recommended["precision"] >= 0.9
    assert recommended["recall"] == 0.2903
    assert recommended["matched_target"] is True


def test_recommend_threshold_still_picks_a_clean_separation():
    from atomzero.calibrate import fit_isotonic, recommend_threshold

    mapping = fit_isotonic([0.1, 0.9], [0, 1])
    recommended = recommend_threshold([0.1, 0.9], [0, 1], mapping,
                                      target_precision=0.9)
    assert recommended["precision"] == 1.0
    assert recommended["recall"] == 1.0
    assert recommended["matched_target"] is True


MAPPING = {"x_thresholds": [0.0, 1.0], "y_thresholds": [0.0, 1.0]}
SCORES = [0.1, 0.2, 0.8]
LABELS = [0, 0, 1]


@pytest.mark.parametrize("bad", [
    {"x_thresholds": [0.0, 1.0], "y_thresholds": [0.0]},
    {"x_thresholds": [], "y_thresholds": []},
    {},
    {"x_thresholds": [0.0, 1.0]},
    {"x_thresholds": [1.0, 0.0], "y_thresholds": [0.0, 1.0]},
    {"x_thresholds": [0.0, 1.0], "y_thresholds": [1.0, 0.0]},
    {"x_thresholds": [0.0, float("nan")], "y_thresholds": [0.0, 1.0]},
    {"x_thresholds": [0.0, 1.0], "y_thresholds": [-0.1, 1.0]},
    {"x_thresholds": [0.0, 1.0], "y_thresholds": [0.0, 1.1]},
    {"x_thresholds": [0.0], "y_thresholds": [0.0]},
])
def test_predict_rejects_malformed_mapping(bad):
    from atomzero.calibrate import predict

    with pytest.raises(ValueError):
        predict(bad, 0.5)


@pytest.mark.parametrize("bad", [
    {"x_thresholds": [0.0, 1.0], "y_thresholds": [0.0]},
    {"x_thresholds": [], "y_thresholds": []},
    {"x_thresholds": [1.0, 0.0], "y_thresholds": [0.0, 1.0]},
    {"x_thresholds": [0.0, 1.0], "y_thresholds": [1.0, 0.0]},
])
def test_apis_reject_malformed_mapping(bad):
    from atomzero.calibrate import (
        metrics, recommend_threshold, threshold_report)

    with pytest.raises(ValueError):
        metrics(SCORES, LABELS, bad)
    with pytest.raises(ValueError):
        threshold_report(SCORES, LABELS, bad, 0.5)
    with pytest.raises(ValueError):
        recommend_threshold(SCORES, LABELS, bad, target_precision=0.9)


def test_valid_mapping_still_interpolates():
    from atomzero.calibrate import predict

    assert predict(MAPPING, 0.5) == 0.5
    assert predict(MAPPING, -1.0) == 0.0
    assert predict(MAPPING, 2.0) == 1.0


def test_threshold_report_rejects_mismatched_lengths_with_mapping():
    from atomzero.calibrate import threshold_report

    with pytest.raises(ValueError):
        threshold_report([0.1, 0.9], [0, 1, 0], MAPPING, 0.5)
    with pytest.raises(ValueError):
        threshold_report([0.1, 0.9], [0], MAPPING, 0.5)


def test_threshold_report_rejects_empty_with_mapping():
    from atomzero.calibrate import threshold_report

    with pytest.raises(ValueError):
        threshold_report([], [], MAPPING, 0.5)


def test_recommend_threshold_rejects_mismatched_lengths_with_mapping():
    from atomzero.calibrate import recommend_threshold

    with pytest.raises(ValueError):
        recommend_threshold([0.1, 0.9], [0, 1, 0], MAPPING,
                            target_precision=0.9)


def test_recommend_threshold_rejects_empty_with_mapping():
    from atomzero.calibrate import recommend_threshold

    with pytest.raises(ValueError):
        recommend_threshold([], [], MAPPING, target_precision=0.9)


@pytest.mark.parametrize("bad_threshold", [-0.1, 1.1, float("nan"),
                                           float("inf"), "abc"])
def test_threshold_report_rejects_invalid_threshold(bad_threshold):
    from atomzero.calibrate import threshold_report

    with pytest.raises(ValueError):
        threshold_report([0.1, 0.9], [0, 1], MAPPING, bad_threshold)


def test_threshold_report_still_accepts_valid_input():
    from atomzero.calibrate import threshold_report

    report = threshold_report([0.1, 0.9], [0, 1], MAPPING, 0.5)
    assert report["threshold"] == 0.5
    assert report["accepted"] == 1
    assert report["precision"] == 1.0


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


"""Hidden tests for calibrate.recommend_threshold bound validation."""

import csv

import pytest

from atomzero.calibrate import (
    fit_isotonic, main, recommend_threshold)

V204_MAPPING = {"x_thresholds": [0.0, 1.0], "y_thresholds": [0.0, 1.0]}
V204_SCORES = [0.1, 0.9]
V204_LABELS = [0, 1]


@pytest.mark.parametrize("bad", [
    None, "abc", [], -0.1, 1.1, float("nan"), float("inf"),
    float("-inf"), True, False,
])
def test_recommend_threshold_rejects_invalid_target_precision(bad):
    with pytest.raises(ValueError):
        recommend_threshold(
            V204_SCORES, V204_LABELS, V204_MAPPING, target_precision=bad)


@pytest.mark.parametrize("bad", [
    None, "abc", [], -0.1, 1.1, float("nan"), float("inf"),
    float("-inf"), True, False,
])
def test_recommend_threshold_rejects_invalid_min_recall(bad):
    with pytest.raises(ValueError):
        recommend_threshold(V204_SCORES, V204_LABELS, V204_MAPPING, min_recall=bad)


def test_recommend_threshold_rejects_invalid_targets_with_default_mapping():
    with pytest.raises(ValueError):
        recommend_threshold(V204_SCORES, V204_LABELS, target_precision=float("nan"))
    with pytest.raises(ValueError):
        recommend_threshold(V204_SCORES, V204_LABELS, min_recall="abc")


def test_recommend_threshold_accepts_numeric_string_targets():
    expected = recommend_threshold(
        V204_SCORES, V204_LABELS, V204_MAPPING, target_precision=0.9, min_recall=0.0)
    assert recommend_threshold(
        V204_SCORES, V204_LABELS, V204_MAPPING, target_precision="0.9",
        min_recall="0") == expected
    assert expected["threshold"] == (
        recommend_threshold(
            V204_SCORES, V204_LABELS, V204_MAPPING, target_precision=0.9, min_recall=0.0)
    )["threshold"]


def test_control_valid_bounds_and_recommendation_are_unchanged():
    clean = recommend_threshold(
        V204_SCORES, V204_LABELS, V204_MAPPING, target_precision=0.9, min_recall=0.0)
    assert clean["precision"] == 1.0
    assert clean["recall"] == 1.0
    assert clean["matched_target"] is True
    assert recommend_threshold(
        V204_SCORES, V204_LABELS, V204_MAPPING, target_precision=1.0,
        min_recall=1.0)["matched_target"] is True
    assert recommend_threshold(
        V204_SCORES, V204_LABELS, V204_MAPPING, target_precision=0.0,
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
        recommend_threshold([0.1], [0, 1], V204_MAPPING, target_precision=0.9)
    with pytest.raises(ValueError):
        recommend_threshold([], [], V204_MAPPING, target_precision=0.9)
    with pytest.raises(ValueError):
        recommend_threshold(V204_SCORES, V204_LABELS, {}, target_precision=0.9)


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
