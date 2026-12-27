"""Causal Test-Time Training (TTT) / fast-weight linear memory layer.

This module implements an opt-in test-time-training memory branch for
``atomzero.transformer.Block``.  It is inspired by TTT-Linear and Titans:
a small linear model (the *fast weight* ``S``) is updated by gradient descent
on a self-supervised reconstruction objective during the forward pass, and
the updated fast weight is queried to produce the layer output.  All outer
parameters (projections, learned learning-rate gate, output gate, norms and
the initial fast weight) are trained end-to-end by the normal outer optimizer.

The recurrence is evaluated in chunks using an exact, differentiable
triangular solve (the UT / WY representation of the delta rule), so a length
512 sequence takes only ``ceil(512 / chunk)`` batched steps instead of 512
Python-level token steps.  The result is mathematically identical to the
per-token recurrence and is strictly causal.

Notation for one head, one chunk of ``C`` tokens, fast state
``S in R^{d_k x d_v}`` (initialised from ``S_0``, normally zero)::

    k_t = L2Norm(x_t W_k)                     (learned key projection)
    q_t = L2Norm(x_t W_q)                     (learned query projection)
    v_t = x_t W_v                             (self-supervised target)
    beta_t = sigmoid(x_t W_beta + b_beta)     (per-token learned step size)
    o_t = S_t^T q_t                           (retrieval after update)

    inner objective:  l_t(S) = 1/2 ||S^T k_t - v_t||_2^2
    gradient step:    S_t = S_{t-1} - beta_t * grad_S l_t(S_{t-1})
                          = (I - beta_t k_t k_t^T) S_{t-1}
                            + beta_t k_t v_t^T

Let ``K in R^{C x d_k}``, ``V in R^{C x d_v}``, ``Q in R^{C x d_k}`` and
``B = diag(beta_1, ..., beta_C)`` for a chunk.  With
``G = tril(K K^T, -1)`` (strictly lower triangular) define::

    L = I + B G                    (unit lower triangular)
    b = B (V - K S_0)              (C x d_v)
    U = L^{-1} b                   (solved with solve_triangular)
    O = Q S_0 + tril(Q K^T, 0) U   (C x d_v)
    S_C = S_0 + K^T U

This is exactly the unrolled per-token delta update; see
``docs/TTT_FAST_WEIGHT_MEMORY.md`` for the derivation.
"""
from __future__ import annotations

from typing import Iterable, Sequence

import torch
import torch.nn as nn
import torch.nn.functional as F

__all__ = [
    "TTTLinearMemory",
    "TTTMemory",
    "resolve_ttt_layers",
    "normalize_ttt_spec",
]


def _parse_layer_spec(spec: str | Iterable[int] | None, layers: int) -> list[int]:
    """Parse a TTT layer specification into sorted 0-based indices."""
    if spec is None:
        return []
    if isinstance(spec, str):
        text = spec.strip().lower()
        if not text or text in {"none", "off", "false"}:
            return []
        if text == "all":
            return list(range(layers))
        indices: set[int] = set()
        for part in text.split(","):
            part = part.strip()
            if not part:
                continue
            if "-" in part:
                lo_s, hi_s = part.split("-", 1)
                lo, hi = int(lo_s), int(hi_s)
                if lo > hi:
                    raise ValueError(f"invalid TTT layer range: {part!r}")
                indices.update(range(lo, hi + 1))
            else:
                indices.add(int(part))
    else:
        indices = set()
        for item in spec:
            if isinstance(item, bool):
                raise ValueError("TTT layer indices must be integers")
            idx = int(item)
            if idx != item and not isinstance(item, str):
                raise ValueError(f"invalid TTT layer index: {item!r}")
            indices.add(idx)
    if any(i < 0 or i >= layers for i in indices):
        raise ValueError(
            f"TTT layer indices must be in [0, {layers - 1}]: {sorted(indices)}")
    return sorted(indices)


def resolve_ttt_layers(spec: str | Sequence[int] | None, layers: int,
                       every: int = 0) -> list[int]:
    """Resolve ``--ttt-layers`` / ``--ttt-every`` into layer indices.

    ``every`` selects 0-indexed layers ``i`` with ``i % every == 0``.  Passing
    both a non-empty ``spec`` and a positive ``every`` raises ``ValueError``
    so the layer selection is never ambiguous.
    """
    if layers <= 0:
        raise ValueError("layers must be positive")
    if every is not None and (isinstance(every, bool) or every < 0):
        raise ValueError("ttt_every must be a non-negative integer")
    parsed = _parse_layer_spec(spec, layers)
    if parsed and every:
        raise ValueError("specify either ttt_layers or ttt_every, not both")
    if every:
        return [i for i in range(layers) if i % every == 0]
    return parsed


def normalize_ttt_spec(spec: str | Iterable[int] | None, layers: int) -> str:
    """Canonical string form of a TTT layer list, e.g. ``"0,2,4-5"``."""
    indices = _parse_layer_spec(spec, layers)
    return ",".join(str(i) for i in indices)


class TTTLinearMemory(nn.Module):
    """Causal multi-head TTT linear fast-weight memory layer.

    Parameters
    ----------
    dim:
        Model hidden size.
    heads:
        Number of memory heads.  ``dim`` must be divisible by ``heads``.
    chunk_size:
        Chunk length for the exact parallel delta-rule scan.  Must be >= 1.
    eps:
        L2-normalisation epsilon for keys and queries.
    learnable_init:
        If ``True``, the initial fast weight ``S_0`` is a learned parameter
        (initialised to zero).  Otherwise ``S_0 = 0`` is a constant.
    """

    def __init__(self, dim: int, heads: int, chunk_size: int = 32,
                 eps: float = 1e-6, learnable_init: bool = True):
        super().__init__()
        if dim <= 0:
            raise ValueError("dim must be positive")
        if heads <= 0 or dim % heads != 0:
            raise ValueError(
                f"dim ({dim}) must be divisible by heads ({heads})")
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        self.dim = int(dim)
        self.heads = int(heads)
        self.head_dim = self.dim // self.heads
        self.chunk_size = int(chunk_size)
        self.eps = float(eps)

        self.in_norm = nn.LayerNorm(dim)
        self.q_proj = nn.Linear(dim, dim, bias=False)
        self.k_proj = nn.Linear(dim, dim, bias=False)
        self.v_proj = nn.Linear(dim, dim, bias=False)
        # Learned per-token, per-head learning rate (inner-loop step size).
        self.beta_proj = nn.Linear(dim, self.heads)
        # Learned per-token, per-channel output gate for the memory branch.
        self.gate_proj = nn.Linear(dim, dim)
        self.out_norm = nn.LayerNorm(dim)
        self.out_proj = nn.Linear(dim, dim, bias=False)

        # Gate biases start small so the branch is near-zero at init while
        # still receiving informative gradients (unlike zero-initialising the
        # output projection, which would zero the inner gradient on step one).
        nn.init.constant_(self.beta_proj.bias, -2.0)
        nn.init.constant_(self.gate_proj.bias, -2.0)
        self.beta_proj._preserve_bias = True
        self.gate_proj._preserve_bias = True

        if learnable_init:
            self.init_state = nn.Parameter(
                torch.zeros(self.heads, self.head_dim, self.head_dim))
        else:
            self.register_parameter("init_state", None)

    def reset_bias_(self) -> None:
        """Re-apply the small gate biases after a generic weight init pass."""
        nn.init.constant_(self.beta_proj.bias, -2.0)
        nn.init.constant_(self.gate_proj.bias, -2.0)

    def _initial_state(self, batch: int, device: torch.device,
                       dtype: torch.dtype) -> torch.Tensor:
        if self.init_state is None:
            return torch.zeros(batch, self.heads, self.head_dim,
                               self.head_dim, device=device, dtype=dtype)
        return self.init_state.to(device=device, dtype=dtype).unsqueeze(0).expand(
            batch, -1, -1, -1)

    def forward_with_state(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """Run the layer and also return the final fast weights.

        Returns ``(output, final_state)`` where ``final_state`` has shape
        ``(batch, heads, head_dim, head_dim)``.  Exposed for diagnostics and
        tests that check fast-weight adaptation.
        """
        if x.dim() != 3:
            raise ValueError(f"expected (batch, seq, dim), got {tuple(x.shape)}")
        b, t, d = x.shape
        if d != self.dim:
            raise ValueError(f"expected dim {self.dim}, got {d}")
        if t == 0:
            empty_state = self._initial_state(
                b, x.device, torch.float64 if x.dtype == torch.float64
                else torch.float32)
            return x.new_zeros((b, 0, d)), empty_state

        in_dtype = x.dtype
        # The triangular solve and state recurrence run in float32 (or
        # float64 if requested) for stability under AMP.
        work_dtype = torch.float64 if in_dtype == torch.float64 else torch.float32
        h = self.in_norm(x)
        q = self.q_proj(h)
        k = self.k_proj(h)
        v = self.v_proj(h)
        beta = torch.sigmoid(self.beta_proj(h))
        gate = torch.sigmoid(self.gate_proj(h))

        q = q.to(work_dtype).view(b, t, self.heads, self.head_dim)
        k = k.to(work_dtype).view(b, t, self.heads, self.head_dim)
        v = v.to(work_dtype).view(b, t, self.heads, self.head_dim)
        beta = beta.to(work_dtype)  # (b, t, heads)

        q = F.normalize(q, p=2, dim=-1, eps=self.eps)
        k = F.normalize(k, p=2, dim=-1, eps=self.eps)

        # Transpose to (batch, heads, time, head_dim) for per-head scans.
        q = q.transpose(1, 2)
        k = k.transpose(1, 2)
        v = v.transpose(1, 2)
        beta = beta.transpose(1, 2)  # (b, heads, t)

        chunk = self.chunk_size
        pad = (-t) % chunk
        if pad:
            q = F.pad(q, (0, 0, 0, pad))
            k = F.pad(k, (0, 0, 0, pad))
            v = F.pad(v, (0, 0, 0, pad))
            beta = F.pad(beta, (0, pad))

        state = self._initial_state(b, x.device, work_dtype)
        eye = torch.eye(chunk, device=x.device, dtype=work_dtype)
        eye = eye.expand(b, self.heads, chunk, chunk)
        outputs = []

        for start in range(0, t + pad, chunk):
            end = start + chunk
            qc = q[:, :, start:end, :]
            kc = k[:, :, start:end, :]
            vc = v[:, :, start:end, :]
            bc = beta[:, :, start:end]

            kk = torch.matmul(kc, kc.transpose(-1, -2))
            # Strictly lower triangular Gram matrix, row-scaled by beta.
            gram = torch.tril(kk, diagonal=-1)
            lower = eye + bc.unsqueeze(-1) * gram
            target = bc.unsqueeze(-1) * (vc - torch.matmul(kc, state))
            # Unit lower-triangular solve: U = L^{-1} target.
            u = torch.linalg.solve_triangular(
                lower, target, upper=False, unitriangular=True)
            qk = torch.tril(torch.matmul(qc, kc.transpose(-1, -2)))
            oc = torch.matmul(qc, state) + torch.matmul(qk, u)
            outputs.append(oc)
            state = state + torch.matmul(kc.transpose(-1, -2), u)

        out = torch.cat(outputs, dim=2)[:, :, :t, :]
        out = out.transpose(1, 2).contiguous().view(b, t, d)
        out = out.to(in_dtype)
        out = self.out_norm(out)
        out = out * gate.to(out.dtype)
        out = self.out_proj(out)
        return out, state

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.forward_with_state(x)[0]


# Short alias for callers that refer to the module by its family name.
TTTMemory = TTTLinearMemory
