import pytest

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
