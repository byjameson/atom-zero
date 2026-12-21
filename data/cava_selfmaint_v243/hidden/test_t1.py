"""Hidden tests for jepa.ema_update parameter validation."""
from __future__ import annotations

import pytest
import torch
from torch import nn

from atomzero.jepa import ema_update


def _zero(module):
    with torch.no_grad():
        for parameter in module.parameters():
            parameter.zero_()


def test_ema_update_rejects_extra_target_parameters():
    target = nn.Linear(4, 4)
    source = nn.Linear(4, 4, bias=False)
    with pytest.raises(ValueError):
        ema_update(target, source, decay=0.5)


def test_ema_update_rejects_extra_source_parameters():
    target = nn.Linear(4, 4, bias=False)
    source = nn.Linear(4, 4)
    with pytest.raises(ValueError):
        ema_update(target, source, decay=0.5)


def test_ema_update_rejects_shape_mismatch_before_mutating():
    target = nn.Sequential(nn.Linear(4, 4), nn.Linear(4, 4))
    source = nn.Sequential(nn.Linear(4, 4), nn.Linear(4, 2))
    _zero(target)
    before = [parameter.detach().clone() for parameter in target.parameters()]
    with pytest.raises(ValueError):
        ema_update(target, source, decay=0.5)
    for old, new in zip(before, target.parameters()):
        assert torch.equal(old, new.detach())


def test_control_matching_modules_still_update():
    target = nn.Linear(4, 4)
    source = nn.Linear(4, 4)
    _zero(target)
    ema_update(target, source, decay=0.5)
    for target_param, source_param in zip(target.parameters(),
                                         source.parameters()):
        assert torch.allclose(
            target_param, source_param.detach() * 0.5)


def test_control_decay_zero_and_one_boundaries():
    target = nn.Linear(4, 4)
    source = nn.Linear(4, 4)
    _zero(target)
    ema_update(target, source, decay=1.0)
    assert all(not bool(torch.any(p != 0)) for p in target.parameters())
    ema_update(target, source, decay=0.0)
    for target_param, source_param in zip(target.parameters(),
                                         source.parameters()):
        assert torch.allclose(target_param, source_param.detach())


def test_control_invalid_decay_still_rejected():
    target = nn.Linear(4, 4)
    source = nn.Linear(4, 4)
    for decay in (-0.1, 1.1, float("nan")):
        with pytest.raises(ValueError):
            ema_update(target, source, decay=decay)
