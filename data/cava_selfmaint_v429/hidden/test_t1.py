"""Hidden audit67 tests: lora_state_dict misses root LoRALinear A/B.

Target: atomzero/lora.py::lora_state_dict(). The filter only matches keys
ending in .A/.B (or lora_A/B/bias), so a root LoRALinear whose state dict keys
are exactly "A"/"B" returns {}. Root A/B keys must be included; nested and QKV
keys, plain models and detached CPU values stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

import torch
import torch.nn as nn

from atomzero.lora import (
    LoRALinear,
    LoRAMultiheadAttention,
    lora_state_dict,
)


# ---------------------------------------------------------------- defects

def test_defect_root_lora_linear_returns_a_and_b():
    model = LoRALinear(nn.Linear(3, 4), r=2, alpha=4)
    state = lora_state_dict(model)
    assert set(state) == {"A", "B"}


def test_defect_root_lora_linear_values_match():
    model = LoRALinear(nn.Linear(3, 4), r=2, alpha=4)
    state = lora_state_dict(model)
    assert torch.equal(state["A"], model.A.detach().cpu())
    assert torch.equal(state["B"], model.B.detach().cpu())


def test_defect_root_lora_linear_tensors_detached_cpu():
    model = LoRALinear(nn.Linear(3, 4), r=2, alpha=4)
    state = lora_state_dict(model)
    for tensor in state.values():
        assert tensor.requires_grad is False
        assert tensor.device.type == "cpu"


def test_defect_root_lora_linear_includes_no_base_weights():
    model = LoRALinear(nn.Linear(3, 4), r=2, alpha=4)
    state = lora_state_dict(model)
    assert not any(key.startswith("base.") for key in state)
    assert "base.weight" not in state and "base.bias" not in state


def test_defect_root_lora_linear_multi_model_isolated():
    first = LoRALinear(nn.Linear(3, 4), r=1, alpha=2)
    second = LoRALinear(nn.Linear(5, 2), r=3, alpha=6)
    state1 = lora_state_dict(first)
    state2 = lora_state_dict(second)
    assert set(state1) == set(state2) == {"A", "B"}
    assert state1["A"].shape == (1, 3)
    assert state2["B"].shape == (2, 3)


# ---------------------------------------------------------------- controls

def test_control_nested_lora_linear_keys_unchanged():
    class Wrapper(nn.Module):
        def __init__(self):
            super().__init__()
            self.proj = LoRALinear(nn.Linear(3, 4), r=2, alpha=4)

    state = lora_state_dict(Wrapper())
    assert set(state) == {"proj.A", "proj.B"}


def test_control_sequential_lora_linear_keys_unchanged():
    model = nn.Sequential(LoRALinear(nn.Linear(3, 4), r=2, alpha=4))
    state = lora_state_dict(model)
    assert set(state) == {"0.A", "0.B"}


def test_control_multihead_attention_bias_false():
    base = nn.MultiheadAttention(8, 2)
    model = LoRAMultiheadAttention(base, r=2, alpha=4, adapt_bias=False)
    state = lora_state_dict(model)
    assert set(state) == {"lora_A", "lora_B"}


def test_control_multihead_attention_bias_true():
    base = nn.MultiheadAttention(8, 2)
    model = LoRAMultiheadAttention(base, r=2, alpha=4, adapt_bias=True)
    state = lora_state_dict(model)
    assert set(state) == {
        "lora_A", "lora_B", "lora_bias_A", "lora_bias_B"}


def test_control_plain_linear_returns_empty():
    assert lora_state_dict(nn.Linear(3, 4)) == {}
