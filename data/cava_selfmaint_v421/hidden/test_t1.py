"""Hidden audit65 tests: lora_parameters counts non-LoRA trainable parameters.

Target: atomzero/lora.py::lora_parameters(). It returns every parameter with
requires_grad=True instead of only LoRA A/B parameters, so an unfrozen base
Linear or an extra unfrozen layer is counted as LoRA. It must select the
LoRA parameter names only; valid LoRALinear/LoRAMultiheadAttention adapters,
bias adapters and frozen base behavior stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import torch
import torch.nn as nn

from atomzero.lora import (
    LoRALinear,
    LoRAMultiheadAttention,
    count_lora_params,
    lora_parameters,
)


# ---------------------------------------------------------------- defects

def test_defect_unfrozen_linear_has_no_lora_parameters():
    model = nn.Linear(4, 5)
    assert lora_parameters(model) == []
    assert count_lora_params(model) == 0


def test_defect_mixed_model_excludes_extra_unfrozen_linear():
    class Mixed(nn.Module):
        def __init__(self):
            super().__init__()
            self.proj = LoRALinear(nn.Linear(4, 5), r=2, alpha=4)
            self.extra = nn.Linear(4, 5)

    model = Mixed()
    params = lora_parameters(model)
    assert len(params) == 2
    assert {id(p) for p in params} == {
        id(model.proj.A), id(model.proj.B)}
    assert count_lora_params(model) == 18


def test_defect_mixed_model_two_extra_unfrozen_biases_excluded():
    class Mixed(nn.Module):
        def __init__(self):
            super().__init__()
            self.proj = LoRALinear(nn.Linear(3, 4), r=2, alpha=4)
            self.a = nn.Parameter(torch.zeros(7))
            self.b = nn.Parameter(torch.zeros(9))

    model = Mixed()
    assert count_lora_params(model) == 6 + 8
    assert len(lora_parameters(model)) == 2


def test_defect_model_with_only_unfrozen_bias_returns_none():
    model = nn.Module()
    model.bias = nn.Parameter(torch.zeros(5))
    assert lora_parameters(model) == []
    assert count_lora_params(model) == 0


def test_defect_unfrozen_extra_in_nested_module_excluded():
    class Wrapper(nn.Module):
        def __init__(self):
            super().__init__()
            self.inner = nn.Module()
            self.inner.lora = LoRALinear(nn.Linear(4, 3), r=1, alpha=2)
            self.inner.head = nn.Linear(4, 2)

    model = Wrapper()
    names = [name for name, param in model.named_parameters()
             if any(p is param for p in lora_parameters(model))]
    assert names == ["inner.lora.A", "inner.lora.B"]
    assert count_lora_params(model) == (4 + 3)


# ---------------------------------------------------------------- controls

def test_control_root_lora_linear_returns_a_and_b():
    model = LoRALinear(nn.Linear(4, 5), r=2, alpha=4)
    params = lora_parameters(model)
    assert len(params) == 2
    assert {id(p) for p in params} == {id(model.A), id(model.B)}
    assert count_lora_params(model) == 8 + 10


def test_control_nested_lora_linear_count():
    model = nn.Sequential(LoRALinear(nn.Linear(4, 5), r=2, alpha=4))
    assert count_lora_params(model) == 8 + 10


def test_control_multihead_attention_adapt_bias_false():
    base = nn.MultiheadAttention(8, 2)
    model = LoRAMultiheadAttention(base, r=2, alpha=4, adapt_bias=False)
    names = [name for name, param in model.named_parameters()
             if any(p is param for p in lora_parameters(model))]
    assert sorted(names) == ["lora_A", "lora_B"]
    assert count_lora_params(model) == 2 * 8 + 24 * 2


def test_control_multihead_attention_adapt_bias_true():
    base = nn.MultiheadAttention(8, 2)
    model = LoRAMultiheadAttention(base, r=2, alpha=4, adapt_bias=True)
    names = [name for name, param in model.named_parameters()
             if any(p is param for p in lora_parameters(model))]
    assert sorted(names) == [
        "lora_A", "lora_B", "lora_bias_A", "lora_bias_B"]
    assert count_lora_params(model) == 16 + 48 + 2 + 48


def test_control_frozen_lora_parameters_still_selected():
    model = LoRALinear(nn.Linear(4, 5), r=2, alpha=4)
    model.A.requires_grad = False
    assert count_lora_params(model) == 8 + 10
