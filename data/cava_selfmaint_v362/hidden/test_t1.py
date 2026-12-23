"""Hidden tests for jepa.fit_linear_map ridge validation.

Defect: ``if ridge < 0`` accepts NaN, infinity and booleans (and leaks
TypeError for non-numeric values) instead of rejecting every non-finite or
non-numeric ridge with ValueError.
"""
from __future__ import annotations

import pytest
import torch

from atomzero.jepa import fit_linear_map


@pytest.mark.parametrize("ridge", [
    float("nan"),
    float("inf"),
    True,
    "0.1",
    None,
])
def test_fit_linear_map_rejects_invalid_ridge(ridge):
    torch.manual_seed(0)
    source = torch.randn(4, 3)
    target = torch.randn(4, 2)
    with pytest.raises(ValueError):
        fit_linear_map(source, target, ridge=ridge)


def test_control_zero_positive_and_integer_ridge_return_finite_maps():
    torch.manual_seed(1)
    source = torch.randn(6, 3)
    target = torch.randn(6, 2)
    for ridge in (0, 0.0, 1e-3, 1, 2.5):
        weights = fit_linear_map(source, target, ridge=ridge)
        assert weights.shape == (3, 2)
        assert bool(torch.isfinite(weights).all())


def test_control_negative_ridge_still_value_error():
    torch.manual_seed(2)
    source = torch.randn(4, 3)
    target = torch.randn(4, 2)
    for ridge in (-1, -0.001, float("-inf")):
        with pytest.raises(ValueError):
            fit_linear_map(source, target, ridge=ridge)


def test_control_bad_shapes_still_value_error():
    with pytest.raises(ValueError):
        fit_linear_map(torch.randn(3), torch.randn(3, 2))
    with pytest.raises(ValueError):
        fit_linear_map(torch.randn(3, 2), torch.randn(4, 2))
    with pytest.raises(ValueError):
        fit_linear_map(torch.randn(0, 2), torch.randn(0, 2))
