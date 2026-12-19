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
