def _mapping():
    from atomzero.calibrate import fit_isotonic

    return fit_isotonic([0.0, 1.0], [0, 1])


def test_predict_rejects_non_finite_scores():
    from atomzero.calibrate import predict

    mapping = _mapping()
    for value in (float("nan"), float("inf"), float("-inf")):
        try:
            predict(mapping, value)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {value!r}")


def test_predict_still_interpolates_finite_scores():
    from atomzero.calibrate import predict

    mapping = _mapping()
    assert predict(mapping, 0.0) == 0.0
    assert predict(mapping, 1.0) == 1.0
