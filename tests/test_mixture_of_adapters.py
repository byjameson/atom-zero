"""CPU tests for the mixture-of-adapters prototype."""
from __future__ import annotations

import torch

from research.mixture_of_adapters import LoRAExpert, MixtureOfAdapters


def test_shape_and_weights() -> None:
    model = MixtureOfAdapters(dim=16, experts=4, rank=2, top_k=2)
    x = torch.randn(3, 5, 16)
    out, aux = model(x)
    assert out.shape == x.shape
    assert torch.isfinite(aux)
    assert float(aux.detach()) >= 0


def test_experts_start_at_zero() -> None:
    model = MixtureOfAdapters(dim=8, experts=3, rank=2, top_k=1)
    out, _ = model(torch.randn(2, 4, 8))
    assert torch.allclose(out, torch.zeros_like(out), atol=1e-7)


def test_nonzero_expert_changes_output() -> None:
    model = MixtureOfAdapters(dim=8, experts=2, rank=1, top_k=1)
    for expert in model.expert:
        expert.b.weight.data.fill_(1.0)
    x = torch.randn(1, 2, 8)
    out, _ = model(x)
    assert not torch.allclose(out, torch.zeros_like(out))


def test_gradients_reach_router_and_expert() -> None:
    model = MixtureOfAdapters(dim=8, experts=2, rank=1, top_k=1)
    for expert in model.expert:
        expert.b.weight.data.fill_(1.0)
    out, aux = model(torch.randn(1, 3, 8))
    (out.square().mean() + aux).backward()
    assert model.router.weight.grad is not None
    assert any(expert.b.weight.grad is not None
               and expert.b.weight.grad.abs().sum() > 0
               for expert in model.expert)


def test_balance_zero_disables_aux() -> None:
    model = MixtureOfAdapters(dim=8, experts=2, rank=1, top_k=1,
                              balance=0.0)
    _, aux = model(torch.randn(1, 2, 8))
    assert float(aux) == 0.0


def test_top_k_validation() -> None:
    for bad in (0, 5):
        try:
            MixtureOfAdapters(dim=8, experts=4, rank=1, top_k=bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"top_k={bad} should fail")


def test_lora_expert_scale() -> None:
    expert = LoRAExpert(8, 8, rank=2, alpha=4)
    assert expert.scale == 2.0
