def test_fit_isotonic_accepts_numpy_arrays():
    import numpy as np

    from atomzero.calibrate import calibrate, fit_isotonic

    scores = np.array([0.1, 0.2, 0.3])
    labels = np.array([0, 0, 1])
    mapping = fit_isotonic(scores, labels)
    assert mapping["x_thresholds"] == [0.1, 0.2, 0.3]
    assert len(mapping["y_thresholds"]) == 3
    curve = calibrate(scores, labels)
    assert len(curve) == 3


def test_fit_isotonic_rejects_empty_input():
    import pytest

    from atomzero.calibrate import fit_isotonic

    with pytest.raises(ValueError):
        fit_isotonic([], [])
