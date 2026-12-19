import pytest

MAPPING = {"x_thresholds": [0.0, 1.0], "y_thresholds": [0.0, 1.0]}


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
