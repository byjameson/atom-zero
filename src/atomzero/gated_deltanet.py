"""Gated DeltaNet linear attention layer (Yang et al., 2024/2025).

This module implements the gated delta rule with an exact chunkwise-parallel
training path and a step-by-step recurrent reference path. Both paths are
causal and differentiable in pure PyTorch.

Equations (per batch item and per head; ``H_t`` is the fast-weight memory in
``R^{d_k x d_v}``, ``q_t, k_t in R^{d_k}`` and ``v_t in R^{d_v}``)::

    g_t      = a_proj(x_t) + decay_bias
    log a_t  = -softplus(g_t)                  # a_t = sigmoid(-g_t) in (0, 1)
    b_t      = sigmoid(b_proj(x_t) + beta_bias) # beta_t in (0, 1)
    q_t      = l2norm(q_raw_t), k_t = l2norm(k_raw_t)

    H_t = a_t * (I - b_t * k_t k_t^T) H_{t-1} + b_t * k_t v_t^T
    o_t = H_t^T q_t

    y_t = RMSNorm(o_t) * SiLU(z_proj(x_t))      # gated RMSNorm output
    return out_proj(y_t)

Before the recurrence, ``q_raw, k_raw, v`` come from one linear projection,
a causal depthwise convolution (kernel size 4) and SiLU, matching the short
convolution used in Gated DeltaNet / Mamba-style linear-attention blocks.

Chunkwise derivation
--------------------
Within a chunk of length ``L`` let ``G_t = prod_{j<=t} a_j`` and
``r_{t,i} = G_t / G_i = exp(logG_t - logG_i)`` for ``i <= t``. Unrolling the
recurrence yields the unit-lower-triangular system::

    (I + M) W = diag(b) (V - diag(G) K H_prev)
    M_{t,i} = b_t * r_{t,i} * (k_t . k_i)        for i < t (else 0)
    O       = diag(G) (Q H_prev) + A W
    A_{t,i} = r_{t,i} * (q_t . k_i)              for i <= t (else 0)
    H_end   = G_{L-1} H_prev + K^T diag(r_{L-1,i}) W

where rows of ``K, V, Q, O, W`` are time steps. All pairwise decays are
``exp(non-positive) <= 1`` so the chunk path does not divide by small
cumulative products. The triangular solve is done in float32.

Simplifications vs. the paper / Qwen3-Next-style implementations
-----------------------------------------------------------------
* The decay gate ``a_t`` and write gate ``b_t`` are scalar per head per token
  (input dependent), not per-channel vectors.
* ``q`` and ``k`` are L2-normalized (per head), as in the paper; no extra
  ``1/sqrt(d_k)`` scale is applied after normalization.
* No Gated Value Attention / grouped heads (GVA), no attention sink, and no
  reinforcement-learning or fused-kernel optimizations. Heads have equal
  key/value dimensions (``head_dim = dim // heads``).
* The short causal convolution and the output gate are kept because they are
  cheap and standard for hybrid quality; set ``conv_kernel=1`` to disable the
  convolution (it still remains a depthwise 1x1 projection).
* There is no KV/state cache yet; generation recomputes the full bounded
  prefix exactly like the dense ``TransformerLM`` path.
"""
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F

__all__ = [
    "GatedDeltaNet",
    "RMSNorm",
    "gated_delta_rule_recurrent",
    "gated_delta_rule_chunkwise",
]


class RMSNorm(nn.Module):
    """Root-mean-square layer norm over the last dimension."""

    def __init__(self, dim: int, eps: float = 1e-6):
        super().__init__()
        self.eps = float(eps)
        self.weight = nn.Parameter(torch.ones(dim))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        norm = torch.rsqrt(x.pow(2).mean(dim=-1, keepdim=True) + self.eps)
        return x * norm * self.weight


def gated_delta_rule_recurrent(q: torch.Tensor, k: torch.Tensor,
                               v: torch.Tensor, log_alpha: torch.Tensor,
                               beta: torch.Tensor) -> tuple[torch.Tensor,
                                                             torch.Tensor]:
    """Step-by-step gated delta rule reference.

    Shapes: ``q, k: (B, H, T, d_k)``, ``v: (B, H, T, d_v)``,
    ``log_alpha, beta: (B, H, T)``. Computes in the input dtype, so callers
    that want float32 stability should pass float32 tensors.
    """
    b, h, t, dk = q.shape
    dv = v.shape[-1]
    state = q.new_zeros((b, h, dk, dv))
    outs = []
    for step in range(t):
        q_t = q[:, :, step]
        k_t = k[:, :, step]
        v_t = v[:, :, step]
        alpha_t = torch.exp(log_alpha[:, :, step])
        beta_t = beta[:, :, step]
        # pred = H_{t-1}^T k_t
        pred = torch.einsum("bhkv,bhk->bhv", state, k_t)
        delta = beta_t[..., None] * (v_t - alpha_t[..., None] * pred)
        state = (alpha_t[..., None, None] * state
                 + k_t[..., :, None] * delta[..., None, :])
        outs.append(torch.einsum("bhkv,bhk->bhv", state, q_t))
    if not outs:
        return q.new_zeros((b, h, 0, dv)), state
    return torch.stack(outs, dim=2), state


def gated_delta_rule_chunkwise(q: torch.Tensor, k: torch.Tensor,
                               v: torch.Tensor, log_alpha: torch.Tensor,
                               beta: torch.Tensor,
                               chunk_size: int = 64
                               ) -> tuple[torch.Tensor, torch.Tensor]:
    """Chunkwise-parallel gated delta rule (exact for any chunk size).

    Inputs match :func:`gated_delta_rule_recurrent`. This path is intended for
    training and should be run in float32 for the triangular solve; callers
    upcast mixed-precision activations before calling.
    """
    if chunk_size < 1:
        raise ValueError("chunk_size must be >= 1")
    b, h, t, dk = q.shape
    dv = v.shape[-1]
    state = q.new_zeros((b, h, dk, dv))
    if t == 0:
        return q.new_zeros((b, h, 0, dv)), state

    outs = []
    for start in range(0, t, chunk_size):
        end = min(start + chunk_size, t)
        length = end - start
        qc = q[:, :, start:end]
        kc = k[:, :, start:end]
        vc = v[:, :, start:end]
        log_g = torch.cumsum(log_alpha[:, :, start:end], dim=-1)
        g = torch.exp(log_g)
        device = q.device
        inclusive = torch.ones((length, length), dtype=torch.bool,
                               device=device).tril()
        strict = torch.ones((length, length), dtype=torch.bool,
                            device=device).tril(-1)

        diff = log_g.unsqueeze(-1) - log_g.unsqueeze(-2)
        # For t >= i, diff <= 0. Clamp before exp so the discarded upper
        # triangle cannot overflow when a chunk decays very strongly.
        decay = torch.exp(diff.clamp(max=0.0))

        scores = qc @ kc.transpose(-1, -2)
        attn = (scores * decay).masked_fill(~inclusive, 0.0)

        kk = kc @ kc.transpose(-1, -2)
        m = beta[:, :, start:end, None] * decay * kk
        m = m.masked_fill(~strict, 0.0)
        eye = torch.eye(length, dtype=qc.dtype, device=device)
        system = eye.unsqueeze(0).unsqueeze(0) + m

        # K H_prev has row t = k_t^T H_prev = (H_prev^T k_t)^T.
        k_h = kc @ state
        rhs = beta[:, :, start:end, None] * (
            vc - g.unsqueeze(-1) * k_h)
        w = torch.linalg.solve_triangular(
            system, rhs, upper=False, unitriangular=True)

        q_h = qc @ state
        chunk_out = g.unsqueeze(-1) * q_h + attn @ w
        outs.append(chunk_out)

        log_g_last = log_g[..., -1:]
        ratio = torch.exp((log_g_last - log_g).clamp(max=0.0))
        state = (torch.exp(log_g_last).unsqueeze(-1) * state
                 + kc.transpose(-1, -2) @ (w * ratio.unsqueeze(-1)))

    return torch.cat(outs, dim=2), state


class GatedDeltaNet(nn.Module):
    """Gated DeltaNet sequence mixer replacing full attention in a Block."""

    def __init__(self, dim: int, heads: int, chunk_size: int = 64,
                 impl: str = "chunk", conv_kernel: int = 4,
                 eps: float = 1e-6):
        super().__init__()
        if dim % heads != 0:
            raise ValueError("dim must be divisible by heads")
        if impl not in ("chunk", "recurrent"):
            raise ValueError("impl must be 'chunk' or 'recurrent'")
        if conv_kernel < 1:
            raise ValueError("conv_kernel must be >= 1")
        if chunk_size < 1:
            raise ValueError("chunk_size must be >= 1")
        self.dim = int(dim)
        self.heads = int(heads)
        self.head_dim = dim // heads
        self.chunk_size = int(chunk_size)
        self.impl = impl
        self.conv_kernel = int(conv_kernel)
        self.eps = float(eps)

        self.in_proj = nn.Linear(dim, 3 * dim, bias=False)
        self.conv = nn.Conv1d(
            3 * dim, 3 * dim, kernel_size=conv_kernel, groups=3 * dim,
            bias=True)
        nn.init.normal_(self.conv.weight, mean=0.0, std=0.02)
        nn.init.zeros_(self.conv.bias)
        self.z_proj = nn.Linear(dim, dim, bias=False)
        self.out_proj = nn.Linear(dim, dim, bias=False)
        # Per-head scalar gates. ``decay_bias = -4`` makes the initial decay
        # alpha = sigmoid(4) ~= 0.982 per token (memory horizon ~55 tokens),
        # instead of a very short ~1.4-token horizon at alpha = 0.5.
        self.a_proj = nn.Linear(dim, heads, bias=False)
        self.b_proj = nn.Linear(dim, heads, bias=False)
        self.decay_bias = nn.Parameter(torch.full((heads,), -4.0))
        self.beta_bias = nn.Parameter(torch.zeros(heads))
        self.o_norm = RMSNorm(self.head_dim, eps=eps)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        b, t, dim = x.shape
        dtype = x.dtype
        qkv = self.in_proj(x)
        qkv = qkv.transpose(1, 2)
        if self.conv_kernel > 1:
            qkv = F.pad(qkv, (self.conv_kernel - 1, 0))
        qkv = self.conv(qkv)
        qkv = F.silu(qkv)
        qkv = qkv.transpose(1, 2)
        q, k, v = qkv.chunk(3, dim=-1)

        h = self.heads
        dh = self.head_dim
        q = q.view(b, t, h, dh).transpose(1, 2)
        k = k.view(b, t, h, dh).transpose(1, 2)
        v = v.view(b, t, h, dh).transpose(1, 2)
        q = F.normalize(q, p=2, dim=-1, eps=self.eps)
        k = F.normalize(k, p=2, dim=-1, eps=self.eps)

        # Gate projections (B, T, H) -> (B, H, T).
        a = self.a_proj(x) + self.decay_bias[None, None, :]
        log_alpha = -F.softplus(a).transpose(1, 2)
        beta = torch.sigmoid(
            self.b_proj(x) + self.beta_bias[None, None, :]).transpose(1, 2)

        # Compute the recurrent core in float32 for numerical stability. The
        # chunk path uses a triangular solve and long decay products; the
        # recurrent reference is also cheap enough at test sizes.
        qf = q.float()
        kf = k.float()
        vf = v.float()
        log_alpha = log_alpha.float()
        beta = beta.float()
        if self.impl == "chunk":
            o, _ = gated_delta_rule_chunkwise(
                qf, kf, vf, log_alpha, beta, chunk_size=self.chunk_size)
        else:
            o, _ = gated_delta_rule_recurrent(
                qf, kf, vf, log_alpha, beta)
        o = o.to(dtype)

        # o: (B, H, T, dh) -> (B, T, H, dh)
        o = o.transpose(1, 2).contiguous().view(b, t, h, dh)
        o = self.o_norm(o)
        z = self.z_proj(x).view(b, t, h, dh)
        y = o * F.silu(z)
        y = y.reshape(b, t, dim)
        return self.out_proj(y)
