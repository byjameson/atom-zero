"""Hidden audit66 tests: jepa.sigreg directions shape validation.

Target: atomzero/jepa.py::sigreg(). directions is indexed as
directions.shape[1] assuming 2-D: 1-D/0-D/3-D tensors and non-tensors leak
IndexError/AttributeError/RuntimeError instead of ValueError, and one-row z
returns before validating directions. Malformed directions must raise
ValueError("directions must be (M, dim)") even for one-row z; valid controls
stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import pytest
import torch

from atomzero.jepa import sigreg


def _z(rows=10, dim=4):
    torch.manual_seed(0)
    return torch.randn(rows, dim)


# ---------------------------------------------------------------- defects

def test_defect_1d_directions_raises_value_error():
    with pytest.raises(ValueError, match="directions must be"):
        sigreg(_z(), torch.randn(4))


def test_defect_0d_directions_raises_value_error():
    with pytest.raises(ValueError, match="directions must be"):
        sigreg(_z(), torch.tensor(1.0))


def test_defect_3d_directions_raises_value_error():
    with pytest.raises(ValueError, match="directions must be"):
        sigreg(_z(), torch.randn(2, 4, 5))


def test_defect_non_tensor_directions_raises_value_error():
    with pytest.raises(ValueError, match="directions must be"):
        sigreg(_z(), [1.0, 2.0, 3.0, 4.0])


def test_defect_one_row_malformed_directions_rejected():
    with pytest.raises(ValueError, match="directions must be"):
        sigreg(_z(rows=1), torch.randn(4))


def test_defect_one_row_wrong_width_directions_rejected():
    with pytest.raises(ValueError, match="directions must be"):
        sigreg(_z(rows=1), torch.randn(2, 5))


# ---------------------------------------------------------------- controls

def test_control_valid_2d_directions_finite():
    z = _z()
    directions = torch.randn(5, 4)
    value = sigreg(z, directions)
    assert value.ndim == 0
    assert torch.isfinite(value)


def test_control_wrong_width_2d_directions_rejected():
    with pytest.raises(ValueError, match="directions must be"):
        sigreg(_z(), torch.randn(2, 5))


def test_control_one_row_valid_directions_returns_zero():
    value = sigreg(_z(rows=1), torch.randn(2, 4))
    assert value.item() == 0.0


def test_control_one_row_no_directions_returns_zero():
    value = sigreg(_z(rows=1))
    assert value.item() == 0.0


def test_control_non_2d_z_still_rejected():
    with pytest.raises(ValueError, match="z must be"):
        sigreg(torch.randn(10))


def test_control_valid_isotropic_score_unchanged_deterministic():
    z = _z()
    directions = torch.randn(3, 4)
    torch.manual_seed(42)
    first = sigreg(z, directions)
    torch.manual_seed(999)
    second = sigreg(z, directions)
    assert torch.equal(first, second)
