"""Mixture-of-adapters prototype: route between LoRA experts.

This is a research branch, not wired into the product. The goal is cheap
dynamic capacity: keep a shared frozen backbone and add a small router plus N
low-rank experts on selected projections.

The prototype is deliberately framework-light so it can be unit-tested on CPU
and later attached to `atomzero.lora.LoRALinear`.
"""
from __future__ import annotations

import math

import torch
import torch.nn as nn
import torch.nn.functional as F


class LoRAExpert(nn.Module):
    """A single low-rank expert: y = B(A(x)) * alpha / r."""

    def __init__(self, in_features: int, out_features: int, rank: int = 4,
                 alpha: float | None = None):
        super().__init__()
        self.rank = rank
        self.alpha = float(alpha if alpha is not None else rank)
        self.scale = self.alpha / max(1, rank)
        self.a = nn.Linear(in_features, rank, bias=False)
        self.b = nn.Linear(rank, out_features, bias=False)
        nn.init.kaiming_uniform_(self.a.weight, a=math.sqrt(5))
        nn.init.zeros_(self.b.weight)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.b(self.a(x)) * self.scale


class MixtureOfAdapters(nn.Module):
    """Top-k routed mixture of LoRA experts over a sequence.

    Args:
        dim: hidden size.
        experts: number of low-rank experts.
        rank: LoRA rank.
        top_k: number of experts per token.
        balance: auxiliary load-balancing weight (0 disables).
    """

    def __init__(self, dim: int, experts: int = 4, rank: int = 4,
                 top_k: int = 1, balance: float = 0.01):
        super().__init__()
        if top_k < 1 or top_k > experts:
            raise ValueError("top_k must be in [1, experts]")
        self.dim = dim
        self.experts = experts
        self.top_k = top_k
        self.balance = balance
        self.router = nn.Linear(dim, experts, bias=False)
        self.expert = nn.ModuleList(
            [LoRAExpert(dim, dim, rank) for _ in range(experts)])

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        if x.shape[-1] != self.dim:
            raise ValueError(f"expected dim {self.dim}, got {x.shape[-1]}")
        logits = self.router(x)  # [..., experts]
        probs = F.softmax(logits, dim=-1)
        weights, indices = torch.topk(probs, self.top_k, dim=-1)
        weights = weights / weights.sum(dim=-1, keepdim=True).clamp_min(1e-9)
        # Exact per-token gather path (clear and differentiable).
        flat_x = x.reshape(-1, self.dim)
        flat_idx = indices.reshape(-1, self.top_k)
        flat_w = weights.reshape(-1, self.top_k)
        flat_out = torch.zeros_like(flat_x)
        for slot in range(self.top_k):
            ids = flat_idx[:, slot]
            w = flat_w[:, slot].unsqueeze(-1)
            for expert_id in range(self.experts):
                sel = ids == expert_id
                if not bool(sel.any()):
                    continue
                delta = self.expert[expert_id](flat_x[sel])
                flat_out[sel] = flat_out[sel] + w[sel] * delta
        out = flat_out.reshape_as(x)

        if self.balance > 0:
            # Switch-style auxiliary loss: fraction routed * mean prob.
            one_hot = F.one_hot(indices, self.experts).float()
            fraction = one_hot.mean(dim=tuple(range(one_hot.dim() - 1)))
            mean_prob = probs.mean(dim=tuple(range(probs.dim() - 1)))
            aux = self.balance * self.experts * (fraction * mean_prob).sum()
        else:
            aux = x.new_zeros(())
        return out, aux
