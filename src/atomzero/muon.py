"""Opt-in Muon optimizer for the Atom Zero dense LM trainer.

Muon ("MomentUm Orthogonalized by Newton-Schulz", Jordan et al.) updates
2D hidden weight matrices with a momentum + Nesterov gradient whose singular
values are pushed towards 1 by a small number of Newton-Schulz iterations.
Embeddings, the output head, LayerNorm scales, all biases/1D parameters and
3D depthwise convolution weights (qk/multi-scale causal conv) stay on AdamW.
The optimizer is a single ``torch.optim.Optimizer`` subclass
so checkpoint ``state_dict`` save/load and ``GradScaler`` work unchanged.

References:
  - Keller Jordan, "Muon: An optimizer for hidden layers in neural networks"
  - modded-nanogpt / MuonAdamW (momentum lerp + Nesterov + Newton-Schulz)
  - Moonshot AI, "Muon is scalable" (RMS-matched 0.2*sqrt(max(A,B)) scaling)
"""
from __future__ import annotations

import math
from typing import Iterable

import torch

# Quintic Newton-Schulz coefficients used by the reference Muon implementation.
NS_A, NS_B, NS_C = 3.4445, -4.7750, 2.0315


def newton_schulz_orthogonalize(g: torch.Tensor, steps: int = 5,
                                eps: float = 1e-7) -> torch.Tensor:
    """Approximate the polar factor of a 2D matrix with Newton-Schulz.

    Computes ``X / (||X||_F + eps)`` in float32, then iterates
    ``X <- a X + (b A + c A^2) X`` with ``A = X X^T`` (transposing tall
    matrices first so the smaller dimension is always the row dimension).
    Returns a matrix of the same shape in the input dtype.
    """
    if g.ndim != 2:
        raise ValueError("newton_schulz_orthogonalize expects a 2D tensor")
    if steps < 1:
        raise ValueError("steps must be >= 1")
    dtype = g.dtype
    x = g.float()
    transposed = x.size(0) > x.size(1)
    if transposed:
        x = x.T
    x = x / (x.norm() + eps)
    for _ in range(steps):
        a = x @ x.T
        b = NS_B * a + NS_C * (a @ a)
        x = NS_A * x + b @ x
    if transposed:
        x = x.T
    return x.to(dtype=dtype)


def muon_update_scale(rows: int, cols: int, mode: str = "standard") -> float:
    """Shape-dependent multiplier for an orthogonalized update.

    ``standard`` is the Keller Jordan Muon convention
    ``max(1, rows / cols) ** 0.5``.  ``rms`` is the Moonshot/modded-nanogpt
    RMS-matched convention ``0.2 * max(rows, cols) ** 0.5``; with it the
    per-element RMS of the orthogonalized update is about 0.2 independent of
    shape, so ``--muon-lr`` can be chosen on the AdamW learning-rate scale.
    """
    if rows <= 0 or cols <= 0:
        raise ValueError("matrix dimensions must be positive")
    if mode == "standard":
        return max(1.0, rows / cols) ** 0.5
    if mode == "rms":
        return 0.2 * max(rows, cols) ** 0.5
    raise ValueError(f"unknown muon scale mode: {mode!r}")


# Names that must stay on AdamW even when their weight tensor is 2D.
_NON_MUON_TOKENS = ("tok", "pos", "head", "embed", "embedding")


def is_muon_parameter(name: str, param: torch.Tensor) -> bool:
    """Route 2D hidden projection matrices to Muon, everything else to AdamW.

    Embeddings (token, position) and the tied/un-tied output head are excluded
    by name; 1D parameters (norms, biases) are excluded by rank. Depth-mix
    parameters (e.g. the 2D per-channel pair matrix or the small dynamic gate
    Linear weights/biases) are explicitly excluded by ``depth_mix`` in the
    parameter name and stay on AdamW. 3D depthwise convolution weights
    (``qk_conv`` and ``ms_conv``; shape ``(dim, 1, kernel)``) are excluded by
    rank and stay on AdamW.
    """
    if param.ndim != 2:
        return False
    lowered = name.lower()
    if "depth_mix" in lowered:
        return False
    parts = lowered.split(".")
    # Only inspect the module path, never the final parameter name.
    for part in parts[:-1]:
        if part in _NON_MUON_TOKENS or "embed" in part:
            return False
    return True


def route_parameters(model: torch.nn.Module
                     ) -> tuple[list[tuple[str, torch.Tensor]],
                                list[tuple[str, torch.Tensor]]]:
    """Split trainable named parameters into (muon, adamw) lists."""
    muon: list[tuple[str, torch.Tensor]] = []
    adamw: list[tuple[str, torch.Tensor]] = []
    for name, param in model.named_parameters():
        if not param.requires_grad:
            continue
        if is_muon_parameter(name, param):
            muon.append((name, param))
        else:
            adamw.append((name, param))
    return muon, adamw


class MuonAdamW(torch.optim.Optimizer):
    """Muon on ``use_muon=True`` 2D groups, AdamW on all other parameters.

    Each param group carries ``use_muon`` plus the usual AdamW keys (``lr``,
    ``betas``, ``eps``, ``weight_decay``) and the Muon keys (``muon_momentum``,
    ``muon_ns_steps``, ``muon_nesterov``, ``muon_scale``).  A group's ``lr`` is
    used by whichever rule applies to a parameter, so the trainer can schedule
    Muon and AdamW groups at different base learning rates.

    Muon per-parameter update (decoupled weight decay)::

        buf <- momentum * buf + (1 - momentum) * grad
        upd  = (1 - momentum) * grad + momentum * buf   # Nesterov, if enabled
        upd  = newton_schulz_orthogonalize(upd, ns_steps)
        upd *= muon_update_scale(*shape, muon_scale)
        p   <- p * (1 - lr * weight_decay) - lr * upd

    Non-Muon parameters (and any 1D parameter placed in a Muon group as a
    safety fallback) receive standard decoupled AdamW.
    """

    def __init__(self, params: Iterable, lr: float = 1e-3,
                 betas: tuple[float, float] = (0.9, 0.95),
                 eps: float = 1e-8, weight_decay: float = 0.1,
                 muon_momentum: float = 0.95, muon_ns_steps: int = 5,
                 muon_nesterov: bool = True, muon_scale: str = "standard"):
        if not 0.0 <= muon_momentum < 1.0:
            raise ValueError("muon_momentum must be in [0, 1)")
        if muon_ns_steps < 1:
            raise ValueError("muon_ns_steps must be >= 1")
        if muon_scale not in ("standard", "rms"):
            raise ValueError(f"unknown muon scale mode: {muon_scale!r}")
        defaults = {
            "lr": lr,
            "betas": betas,
            "eps": eps,
            "weight_decay": weight_decay,
            "use_muon": False,
            "muon_momentum": muon_momentum,
            "muon_ns_steps": muon_ns_steps,
            "muon_nesterov": muon_nesterov,
            "muon_scale": muon_scale,
        }
        super().__init__(params, defaults)

    def _adamw_step(self, p: torch.Tensor, group: dict,
                    lr: float, wd: float) -> None:
        beta1, beta2 = group["betas"]
        eps = group["eps"]
        state = self.state[p]
        if "exp_avg" not in state:
            state["step"] = 0
            state["exp_avg"] = torch.zeros_like(p)
            state["exp_avg_sq"] = torch.zeros_like(p)
        state["step"] += 1
        step = state["step"]
        exp_avg = state["exp_avg"]
        exp_avg_sq = state["exp_avg_sq"]
        grad = p.grad
        if wd:
            p.mul_(1 - lr * wd)
        exp_avg.lerp_(grad, 1 - beta1)
        exp_avg_sq.mul_(beta2).addcmul_(grad, grad, value=1 - beta2)
        bias_correction1 = 1 - beta1 ** step
        bias_correction2 = 1 - beta2 ** step
        denom = (exp_avg_sq.sqrt() / math.sqrt(bias_correction2)).add_(eps)
        step_size = lr / bias_correction1
        p.addcdiv_(exp_avg, denom, value=-step_size)

    def _muon_step(self, p: torch.Tensor, group: dict,
                   lr: float, wd: float) -> None:
        grad = p.grad
        if grad.is_sparse:
            raise RuntimeError("MuonAdamW does not support sparse gradients")
        momentum = group["muon_momentum"]
        state = self.state[p]
        buf = state.get("momentum_buffer")
        if buf is None:
            buf = torch.zeros_like(p)
            state["momentum_buffer"] = buf
            state["step"] = 0
        # buf = momentum * buf + (1 - momentum) * grad
        buf.lerp_(grad.to(buf.dtype), 1 - momentum)
        if group["muon_nesterov"]:
            upd = torch.lerp(grad.to(buf.dtype), buf, momentum)
        else:
            upd = buf
        ortho = newton_schulz_orthogonalize(
            upd, steps=group["muon_ns_steps"])
        scale = muon_update_scale(
            p.size(0), p.size(1), mode=group["muon_scale"])
        if scale != 1.0:
            ortho = ortho * scale
        if wd:
            p.mul_(1 - lr * wd)
        p.add_(ortho.to(p.dtype), alpha=-lr)
        state["step"] += 1

    @torch.no_grad()
    def step(self, closure=None):
        loss = None
        if closure is not None:
            with torch.enable_grad():
                loss = closure()
        for group in self.param_groups:
            lr = group["lr"]
            wd = group["weight_decay"]
            use_muon = group.get("use_muon", False)
            for p in group["params"]:
                if p.grad is None:
                    continue
                if use_muon and p.ndim == 2:
                    self._muon_step(p, group, lr, wd)
                else:
                    self._adamw_step(p, group, lr, wd)
        return loss


def build_optimizer(model: torch.nn.Module, optimizer: str = "adamw", *,
                    lr: float = 3e-4,
                    betas: tuple[float, float] = (0.9, 0.95),
                    eps: float = 1e-8,
                    weight_decay: float = 0.1,
                    muon_lr: float = 0.02,
                    muon_momentum: float = 0.95,
                    muon_ns_steps: int = 5,
                    muon_nesterov: bool = True,
                    muon_weight_decay: float | None = None,
                    muon_scale: str = "standard"):
    """Build the trainer optimizer; ``adamw`` is the unchanged default."""
    name = optimizer.lower()
    if name == "adamw":
        return torch.optim.AdamW(
            model.parameters(), lr=lr, betas=betas, weight_decay=weight_decay)
    if name != "muon":
        raise ValueError(f"unknown optimizer: {optimizer!r}")
    muon_params, adamw_params = route_parameters(model)
    muon_wd = weight_decay if muon_weight_decay is None else muon_weight_decay
    groups = []
    if muon_params:
        groups.append({
            "params": [p for _, p in muon_params],
            "lr": muon_lr,
            "weight_decay": muon_wd,
            "use_muon": True,
            "muon_momentum": muon_momentum,
            "muon_ns_steps": muon_ns_steps,
            "muon_nesterov": muon_nesterov,
            "muon_scale": muon_scale,
        })
    if adamw_params:
        groups.append({
            "params": [p for _, p in adamw_params],
            "lr": lr,
            "betas": betas,
            "eps": eps,
            "weight_decay": weight_decay,
            "use_muon": False,
        })
    if not groups:
        raise ValueError("model has no trainable parameters")
    return MuonAdamW(
        groups, lr=lr, betas=betas, eps=eps, weight_decay=weight_decay,
        muon_momentum=muon_momentum, muon_ns_steps=muon_ns_steps,
        muon_nesterov=muon_nesterov, muon_scale=muon_scale)
