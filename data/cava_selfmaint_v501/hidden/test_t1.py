"""Hidden audit85 tests: calibrate.recommend_threshold non-finite bound overflow.

Target region: atomzero/calibrate.py::recommend_threshold (lines 227:230).
The bounds conversion catches only `(TypeError, ValueError)`; huge integers
like 10**400 raise OverflowError from `float(value)` instead of the documented
ValueError("invalid <name>: ..."). Base tests below fail with OverflowError.
"""
from __future__ import annotations

import pytest

from atomzero.calibrate import recommend_threshold

SCORES = [0.1, 0.2, 0.8, 0.9]
LABELS = [0, 0, 1, 1]


def test_huge_target_precision_raises_value_error():
    with pytest.raises(ValueError, match="invalid target_precision"):
        recommend_threshold(SCORES, LABELS, target_precision=10**400)


def test_huge_min_recall_raises_value_error():
    with pytest.raises(ValueError, match="invalid min_recall"):
        recommend_threshold(SCORES, LABELS, min_recall=10**400)


def test_negative_huge_target_precision_raises_value_error():
    with pytest.raises(ValueError, match="invalid target_precision"):
        recommend_threshold(SCORES, LABELS, target_precision=-(10**400))


def test_negative_huge_min_recall_raises_value_error():
    with pytest.raises(ValueError, match="invalid min_recall"):
        recommend_threshold(SCORES, LABELS, min_recall=-(10**400))


def test_none_target_precision_raises_value_error():
    with pytest.raises(ValueError, match="invalid target_precision"):
        recommend_threshold(SCORES, LABELS, target_precision=None)


def test_none_min_recall_raises_value_error():
    with pytest.raises(ValueError, match="invalid min_recall"):
        recommend_threshold(SCORES, LABELS, min_recall=None)


def test_string_target_precision_raises_value_error():
    with pytest.raises(ValueError, match="invalid target_precision"):
        recommend_threshold(SCORES, LABELS, target_precision="bad")


def test_string_min_recall_raises_value_error():
    with pytest.raises(ValueError, match="invalid min_recall"):
        recommend_threshold(SCORES, LABELS, min_recall="bad")


def test_bool_target_precision_is_rejected_as_value_error():
    with pytest.raises(ValueError, match="invalid target_precision"):
        recommend_threshold(SCORES, LABELS, target_precision=True)


def test_nan_target_precision_is_rejected_as_value_error():
    with pytest.raises(ValueError, match="finite"):
        recommend_threshold(SCORES, LABELS, target_precision=float("nan"))


def test_inf_min_recall_is_rejected_as_value_error():
    with pytest.raises(ValueError, match="finite"):
        recommend_threshold(SCORES, LABELS, min_recall=float("inf"))


def test_valid_bounds_still_return_recommendation_mapping():
    result = recommend_threshold(
        SCORES, LABELS, target_precision=0.9, min_recall=0.5)
    assert isinstance(result, dict)
    assert isinstance(result["threshold"], float)
    assert isinstance(result["matched_target"], bool)
