"""Hidden audit64 tests: jepa.sadl_supply non-finite demand_zero.

Target: atomzero/jepa.py::sadl_supply(). The positivity check
`if float(zero_value) <= 0` is false for NaN, so demand_zero=NaN bypasses
validation and returns a NaN loss; +inf also passes. Non-finite demand_zero
must raise ValueError("demand_zero must be positive"); valid positive inputs,
zero/negative rejection and gradient flow stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import math

import pytest
import torch

from atomzero.jepa import sadl_supply


def _inputs():
    torch.manual_seed(0)
    return torch.randn(8, 4), torch.randn(8, 4)


# ---------------------------------------------------------------- defects

def test_defect_nan_scalar_demand_zero_rejected():
    hidden, endpoint = _inputs()
    with pytest.raises(ValueError, match="demand_zero must be positive"):
        sadl_supply(hidden, endpoint, demand_reg=0.5,
                    demand_zero=float("nan"))


def test_defect_positive_inf_scalar_demand_zero_rejected():
    hidden, endpoint = _inputs()
    with pytest.raises(ValueError, match="demand_zero must be positive"):
        sadl_supply(hidden, endpoint, demand_reg=0.5,
                    demand_zero=float("inf"))


def test_defect_nan_tensor_demand_zero_rejected():
    hidden, endpoint = _inputs()
    with pytest.raises(ValueError, match="demand_zero must be positive"):
        sadl_supply(hidden, endpoint, demand_reg=0.5,
                    demand_zero=torch.tensor(float("nan")))


def test_defect_inf_tensor_demand_zero_rejected():
    hidden, endpoint = _inputs()
    with pytest.raises(ValueError, match="demand_zero must be positive"):
        sadl_supply(hidden, endpoint, demand_reg=0.5,
                    demand_zero=torch.tensor(float("inf")))


def test_defect_nan_demand_zero_single_row_rejected():
    hidden = torch.randn(1, 4)
    endpoint = torch.randn(1, 4)
    with pytest.raises(ValueError, match="demand_zero must be positive"):
        sadl_supply(hidden, endpoint, demand_reg=0.5,
                    demand_zero=float("nan"))


# ---------------------------------------------------------------- controls

def test_control_valid_demand_zero_returns_finite_loss():
    hidden, endpoint = _inputs()
    loss = sadl_supply(hidden, endpoint, demand_reg=0.5, demand_zero=1.0)
    assert loss.ndim == 0
    assert math.isfinite(float(loss))


def test_control_zero_and_negative_demand_zero_still_rejected():
    hidden, endpoint = _inputs()
    for bad in (0.0, -1.0, torch.tensor(0.0)):
        with pytest.raises(ValueError, match="demand_zero must be positive"):
            sadl_supply(hidden, endpoint, demand_reg=0.5, demand_zero=bad)


def test_control_negative_inf_still_rejected():
    hidden, endpoint = _inputs()
    with pytest.raises(ValueError, match="demand_zero must be positive"):
        sadl_supply(hidden, endpoint, demand_reg=0.5,
                    demand_zero=float("-inf"))


def test_control_tensor_demand_zero_valid():
    hidden, endpoint = _inputs()
    loss = sadl_supply(hidden, endpoint, demand_reg=0.5,
                       demand_zero=torch.tensor(1.0))
    assert math.isfinite(float(loss))


def test_control_gradient_flows_to_hidden():
    hidden, endpoint = _inputs()
    hidden = hidden.clone().requires_grad_(True)
    loss = sadl_supply(hidden, endpoint, demand_reg=0.5, demand_zero=1.0)
    loss.backward()
    assert hidden.grad is not None
    assert torch.isfinite(hidden.grad).all()
