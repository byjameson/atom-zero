"""Small transformer LM and generation helpers for the chat product."""
from __future__ import annotations

import math

import torch
import torch.nn as nn
import torch.nn.functional as F

from atomzero.gated_deltanet import GatedDeltaNet

MODERN_BLOCK_FEATURES = (
    "rope", "rmsnorm", "swiglu", "qk_norm", "value_residual", "gated_attn")

# Opt-in attention-internal causal depthwise short conv on projected q/k/v
# (default off). Placement is frozen: after the qkv projection/chunk and
# before the head reshape, RoPE and QK-norm.
QK_CONV_MODES = ("none", "qkv", "qk")
QK_CONV_KERNEL = 4
QK_CONV_PLACEMENT = "after_qkv_projection_before_rope_qk_norm"

# Opt-in multi-scale causal depthwise convolution residual (default off).
MS_CONV_KERNEL = 4
MS_CONV_DILATIONS = {
    "none": (),
    "3scale": (1, 2, 4),
    "local": (1,),
}


class _ConfigDict(dict):
    """Config dict exposing omitted default feature keys on direct indexing.

    ``config_dict`` omits default-off ``depth_mix`` and ``ms_conv`` keys when
    the model was built from a legacy config without them or without an
    explicit request, so default-off configs stay byte-compatible with
    pre-feature snapshots (matching the qk_conv default-off contract). Direct
    indexing for those keys still yields their default-off values.
    """

    def __missing__(self, key):
        if key == "depth_mix":
            return "none"
        if key == "ms_conv":
            return "none"
        if key == "ms_conv_dilations":
            return []
        if key == "ms_conv_kernel":
            return MS_CONV_KERNEL
        raise KeyError(key)


def _autocast_enabled(device_type: str) -> bool:
    try:
        return torch.is_autocast_enabled(device_type)
    except TypeError:  # older torch without per-device autocast query
        return torch.is_autocast_enabled()


class RMSNorm(nn.Module):
    """Root-mean-square layer norm (no mean subtraction, no bias)."""

    def __init__(self, dim: int, eps: float = 1e-6):
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(dim))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Use the fused RMSNorm kernel when available; the manual elementwise
        # chain costs ~10 kernels forward+backward and dominated modern-block
        # step time. Always return the input dtype: an fp32 weight multiply
        # after casting back used to promote fp16/bfloat16 activations to
        # fp32 under autocast, breaking the fused attention path.
        if hasattr(F, "rms_norm"):
            if x.dtype == torch.float32:
                return F.rms_norm(
                    x, (x.shape[-1],), self.weight.float(), self.eps)
            weight = self.weight.to(x.dtype)
            # Keep low-precision q/k activations in their own dtype instead of
            # letting autocast cast them to fp32 and back around the fused
            # kernel. The fused kernel accumulates the reduction in float32.
            if _autocast_enabled(x.device.type):
                with torch.amp.autocast(x.device.type, enabled=False):
                    y = F.rms_norm(x, (x.shape[-1],), weight, self.eps)
            else:
                y = F.rms_norm(x, (x.shape[-1],), weight, self.eps)
            if y.dtype != x.dtype:
                y = y.to(x.dtype)
            return y
        xf = x.float()
        y = (xf * torch.rsqrt(
            xf.square().mean(dim=-1, keepdim=True) + self.eps)) * self.weight.float()
        return y.to(x.dtype)


class _ZeroInitDepthwiseConv1d(nn.Conv1d):
    """Depthwise Conv1d whose weight is zero-initialized without RNG use.

    ``nn.Conv1d.__init__`` calls ``reset_parameters`` after allocating the
    weight; overriding it with a zero fill keeps the trunk initialization
    RNG stream bit-identical to the default-off control model.
    """

    def reset_parameters(self) -> None:
        nn.init.zeros_(self.weight)


class CausalQKConv(nn.Module):
    """Causal depthwise conv (kernel 4) on projected q/k (and optionally v).

    Input tensors are the projected ``(B, T, D)`` q/k/v chunks; each channel
    is convolved over time independently with left zero padding of
    ``kernel_size - 1`` (= 3) so position ``t`` only sees tokens
    ``t, t-1, t-2, t-3``. The conv is a residual branch:
    ``out = x + conv(x)``. Weight layout is ``(D, 1, 4)`` (3D, routed to
    AdamW), no bias, zero-initialized (so ``out == x`` at step 0).
    ``mode`` is ``"qkv"`` (conv on q, k and v) or ``"qk"`` (conv on q and k
    only; v passes through unchanged).
    """

    def __init__(self, dim: int, mode: str,
                 kernel_size: int = QK_CONV_KERNEL):
        super().__init__()
        if mode not in ("qkv", "qk"):
            raise ValueError(
                f"CausalQKConv mode must be 'qkv' or 'qk', got {mode!r}")
        if int(kernel_size) != QK_CONV_KERNEL:
            raise ValueError(
                f"CausalQKConv kernel_size must be {QK_CONV_KERNEL}, "
                f"got {kernel_size!r}")
        if int(dim) < 1:
            raise ValueError("CausalQKConv dim must be >= 1")
        self.dim = int(dim)
        self.mode = mode
        self.kernel_size = int(kernel_size)
        self.q_conv = _ZeroInitDepthwiseConv1d(
            self.dim, self.dim, kernel_size=self.kernel_size,
            groups=self.dim, bias=False)
        self.k_conv = _ZeroInitDepthwiseConv1d(
            self.dim, self.dim, kernel_size=self.kernel_size,
            groups=self.dim, bias=False)
        self.v_conv = (
            _ZeroInitDepthwiseConv1d(
                self.dim, self.dim, kernel_size=self.kernel_size,
                groups=self.dim, bias=False)
            if mode == "qkv" else None)

    def _apply_conv(self, conv: nn.Conv1d, x: torch.Tensor) -> torch.Tensor:
        if x.dim() != 3:
            raise ValueError(
                f"CausalQKConv expects (B,T,D), got {tuple(x.shape)}")
        b, t, d = x.shape
        if d != self.dim:
            raise ValueError(
                f"CausalQKConv expected dim {self.dim}, got {d}")
        if t == 0:
            return x
        pad = self.kernel_size - 1
        # Conv1d expects (B, C, L); projected q/k/v is (B, T, D), C == D.
        padded = F.pad(x.transpose(1, 2), (pad, 0))
        y = conv(padded)
        if y.shape[-1] > t:
            y = y[..., -t:]
        return x + y.transpose(1, 2)

    def forward(self, q: torch.Tensor, k: torch.Tensor,
                v: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor,
                                          torch.Tensor]:
        q = self._apply_conv(self.q_conv, q)
        k = self._apply_conv(self.k_conv, k)
        if self.v_conv is not None:
            v = self._apply_conv(self.v_conv, v)
        return q, k, v


class MultiScaleCausalConv(nn.Module):
    """Causal multi-scale depthwise conv residual on hidden states (B,T,D).

    For each dilation ``d`` (kernel 4) the sequence is left-padded by
    ``d * (kernel_size - 1)`` zeros and passed through a depthwise Conv1d
    (``groups=dim``, no bias) over ``(B, C, L)``; the last ``T`` outputs are
    taken so position ``t`` only sees tokens at ``t, t-d, t-2d, t-3d``.
    Weights are zero-initialized, so the residual starts at exact zero.
    """

    def __init__(self, dim: int, dilations, kernel_size: int = MS_CONV_KERNEL):
        super().__init__()
        dilations = tuple(int(d) for d in dilations)
        if not dilations or any(d <= 0 for d in dilations):
            raise ValueError(
                "dilations must be a non-empty sequence of positive ints")
        if int(kernel_size) < 1:
            raise ValueError("kernel_size must be >= 1")
        self.dim = int(dim)
        self.kernel_size = int(kernel_size)
        self.dilations = dilations
        self.convs = nn.ModuleList([
            _ZeroInitDepthwiseConv1d(
                self.dim, self.dim, kernel_size=self.kernel_size,
                dilation=d, groups=self.dim, bias=False)
            for d in self.dilations])

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if x.dim() != 3:
            raise ValueError(
                f"MultiScaleCausalConv expects (B,T,D), got {tuple(x.shape)}")
        b, t, d = x.shape
        if d != self.dim:
            raise ValueError(
                f"MultiScaleCausalConv expected dim {self.dim}, got {d}")
        if t == 0:
            return x
        # Conv1d expects (B, C, L); hidden state is (B, T, D) with C == D.
        xc = x.transpose(1, 2)
        out = None
        for conv, dilation in zip(self.convs, self.dilations):
            pad = dilation * (self.kernel_size - 1)
            padded = F.pad(xc, (pad, 0))
            y = conv(padded)
            if y.shape[-1] > t:
                y = y[..., -t:]
            out = y if out is None else out + y
        assert out is not None
        return out.transpose(1, 2)


class SwiGLU(nn.Module):
    """Bias-free SwiGLU MLP: down(silu(gate(x)) * up(x))."""

    def __init__(self, dim: int, ff: int):
        super().__init__()
        self.gate_proj = nn.Linear(dim, ff, bias=False)
        self.up_proj = nn.Linear(dim, ff, bias=False)
        self.down_proj = nn.Linear(ff, dim, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.down_proj(F.silu(self.gate_proj(x)) * self.up_proj(x))


def _rope_tables(seq_len: int, head_dim: int, device, dtype,
                 base: float = 10000.0) -> tuple[torch.Tensor, torch.Tensor]:
    """Return (cos, sin) tables shaped (1, 1, seq_len, head_dim // 2)."""
    if head_dim % 2:
        raise ValueError("RoPE requires an even head_dim")
    inv_freq = 1.0 / (
        base ** (torch.arange(0, head_dim, 2, device=device,
                              dtype=torch.float32) / head_dim))
    positions = torch.arange(seq_len, device=device, dtype=torch.float32)
    freqs = torch.outer(positions, inv_freq)
    cos = freqs.cos()[None, None, :, :].to(dtype)
    sin = freqs.sin()[None, None, :, :].to(dtype)
    return cos, sin


def _reduce_to_shape(grad: torch.Tensor, shape: torch.Size) -> torch.Tensor:
    if len(shape) > grad.dim():
        return grad
    lead = grad.dim() - len(shape)
    dims = list(range(lead))
    for i, size in enumerate(shape):
        if size == 1 and grad.shape[lead + i] != 1:
            dims.append(lead + i)
    if dims:
        grad = grad.sum(dim=dims, keepdim=True)
        if grad.shape != shape:
            grad = grad.reshape(shape)
    return grad


class _RoPEFunction(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x, cos, sin):
        half = x.shape[-1] // 2
        x1, x2 = x[..., :half], x[..., half:]
        y1 = torch.addcmul(x1 * cos, x2, sin, value=-1.0)
        y2 = torch.addcmul(x2 * cos, x1, sin)
        if ctx.needs_input_grad[1] or ctx.needs_input_grad[2]:
            ctx.save_for_backward(x, cos, sin)
        else:
            ctx.save_for_backward(cos, sin)
        return torch.cat((y1, y2), dim=-1)

    @staticmethod
    def backward(ctx, grad):
        need_cos = ctx.needs_input_grad[1]
        need_sin = ctx.needs_input_grad[2]
        if need_cos or need_sin:
            x, cos, sin = ctx.saved_tensors
        else:
            cos, sin = ctx.saved_tensors
        half = grad.shape[-1] // 2
        g1, g2 = grad[..., :half], grad[..., half:]
        # dx1 = g1*cos + g2*sin ; dx2 = g2*cos - g1*sin
        dx1 = torch.addcmul(g1 * cos, g2, sin)
        dx2 = torch.addcmul(g2 * cos, g1, sin, value=-1.0)
        grad_x = torch.cat((dx1, dx2), dim=-1)
        grad_cos = grad_sin = None
        if need_cos or need_sin:
            x1, x2 = x[..., :half], x[..., half:]
            if need_cos:
                # d/dcos = g1*x1 + g2*x2
                grad_cos = _reduce_to_shape(
                    torch.addcmul(g1 * x1, g2, x2), cos.shape)
            if need_sin:
                # d/dsin = g2*x1 - g1*x2
                grad_sin = _reduce_to_shape(
                    torch.addcmul(g2 * x1, g1, x2, value=-1.0), sin.shape)
        return grad_x, grad_cos, grad_sin


def _apply_rope(x: torch.Tensor, cos: torch.Tensor,
                sin: torch.Tensor) -> torch.Tensor:
    """Rotate split-half pairs of x shaped (batch, heads, seq, head_dim)."""
    if cos.dtype != x.dtype:
        cos = cos.to(x.dtype)
    if sin.dtype != x.dtype:
        sin = sin.to(x.dtype)
    if torch.is_grad_enabled() and x.requires_grad:
        return _RoPEFunction.apply(x, cos, sin)
    half = x.shape[-1] // 2
    x1, x2 = x[..., :half], x[..., half:]
    y1 = torch.addcmul(x1 * cos, x2, sin, value=-1.0)
    y2 = torch.addcmul(x2 * cos, x1, sin)
    return torch.cat((y1, y2), dim=-1)


class Block(nn.Module):
    def __init__(self, dim: int, heads: int, ff: int,
                 causal_sdpa: bool = False, ttt_config: dict | None = None,
                 replace_ffn: bool = False, *, rope: bool = False,
                 rmsnorm: bool = False, swiglu: bool = False,
                 qk_norm: bool = False, gated_attn: bool = False,
                 capture_value: bool = False,
                 use_value_residual: bool = False,
                 qk_conv: str = "none",
                 ms_conv: str = "none"):
        super().__init__()
        if not isinstance(qk_conv, str) or qk_conv not in QK_CONV_MODES:
            raise ValueError(
                f"qk_conv must be one of {list(QK_CONV_MODES)}, "
                f"got {qk_conv!r}")
        self.qk_conv_mode = qk_conv
        self.qk_conv = (
            CausalQKConv(dim, qk_conv) if qk_conv != "none" else None)
        if ms_conv not in MS_CONV_DILATIONS:
            raise ValueError(
                f"ms_conv must be one of {sorted(MS_CONV_DILATIONS)}, "
                f"got {ms_conv!r}")
        dilations = MS_CONV_DILATIONS[ms_conv]
        self.ms_conv_mode = ms_conv
        self.ms_conv = (
            MultiScaleCausalConv(dim, dilations) if dilations else None)
        norm = ((lambda: RMSNorm(dim)) if rmsnorm
                else (lambda: nn.LayerNorm(dim)))
        self.ln1 = norm()
        self.attn = nn.MultiheadAttention(dim, heads, batch_first=True)
        if not replace_ffn:
            self.ln2 = norm()
            if swiglu:
                self.mlp = SwiGLU(dim, ff)
            else:
                self.mlp = nn.Sequential(
                    nn.Linear(dim, ff), nn.GELU(), nn.Linear(ff, dim))
        else:
            self.ln2 = None
            self.mlp = None
        self.causal_sdpa = causal_sdpa
        self.heads = heads
        self.head_dim = dim // heads
        self.ttt = None
        if ttt_config is not None:
            from atomzero.ttt_memory import TTTLinearMemory
            self.ttt = TTTLinearMemory(
                dim, heads=int(ttt_config["heads"]),
                chunk_size=int(ttt_config["chunk"]),
                eps=float(ttt_config.get("eps", 1e-6)),
                learnable_init=bool(ttt_config.get("learnable_init", True)))
        self.use_rope = rope
        self.qk_norm = qk_norm
        self.gated_attn = gated_attn
        self.capture_value = capture_value
        self.use_value_residual = use_value_residual
        self.return_value = bool(capture_value or use_value_residual)
        if rope and self.head_dim % 2:
            raise ValueError("RoPE requires an even head_dim")
        if qk_norm:
            self.q_norm = RMSNorm(self.head_dim)
            self.k_norm = RMSNorm(self.head_dim)
        if gated_attn:
            self.attn_gate = nn.Linear(dim, heads)
        if use_value_residual:
            # Convex mix with the first layer's value; 0 = plain value.
            self.value_gate = nn.Parameter(torch.zeros(1))
        self._modern_attention = bool(
            rope or qk_norm or gated_attn or capture_value
            or use_value_residual)
        if self.qk_conv is not None:
            if not self._modern_attention:
                raise ValueError(
                    "qk_conv requires the modern attention path "
                    "(rope/qk_norm/gated_attn/value_residual)")
            if not causal_sdpa:
                raise ValueError("qk_conv requires causal_sdpa=True")

    def _causal_attention(self, h):
        """Causal SDPA using the MultiheadAttention parameter layout.

        Keeping ``self.attn`` as the parameter owner preserves the checkpoint
        keys; this only swaps the attention kernel.
        """
        b, t, dim = h.shape
        qkv = torch.nn.functional.linear(
            h, self.attn.in_proj_weight, self.attn.in_proj_bias)
        q, k, v = qkv.chunk(3, dim=-1)
        q, k, v = (
            z.view(b, t, self.heads, self.head_dim).transpose(1, 2)
            for z in (q, k, v))
        a = torch.nn.functional.scaled_dot_product_attention(
            q, k, v, is_causal=True)
        a = a.transpose(1, 2).contiguous().view(b, t, dim)
        return self.attn.out_proj(a)

    def _modern_attn(self, h, mask, cos_sin, v_first):
        b, t, dim = h.shape
        qkv = F.linear(h, self.attn.in_proj_weight, self.attn.in_proj_bias)
        q, k, v = qkv.chunk(3, dim=-1)
        if self.qk_conv is not None:
            # Frozen placement: causal depthwise conv on projected q/k(/v)
            # before the head reshape, RoPE and QK-norm.
            q, k, v = self.qk_conv(q, k, v)
        q = q.view(b, t, self.heads, self.head_dim).transpose(1, 2)
        k = k.view(b, t, self.heads, self.head_dim).transpose(1, 2)
        v = v.view(b, t, self.heads, self.head_dim).transpose(1, 2)
        if self.use_rope:
            cos, sin = cos_sin
            if cos.dtype != q.dtype:
                cos = cos.to(q.dtype)
            if sin.dtype != q.dtype:
                sin = sin.to(q.dtype)
            q = _apply_rope(q, cos, sin)
            k = _apply_rope(k, cos, sin)
        if self.qk_norm:
            q = self.q_norm(q)
            k = self.k_norm(k)
        value_out = v_first
        if self.capture_value:
            value_out = v
        if self.use_value_residual:
            gate = self.value_gate.to(v.dtype)
            v = (1.0 - gate) * v + gate * v_first
        if self.causal_sdpa:
            a = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        else:
            a = F.scaled_dot_product_attention(q, k, v, attn_mask=mask)
        if self.gated_attn:
            gate = torch.sigmoid(self.attn_gate(h))
            a = a * gate.transpose(1, 2).unsqueeze(-1)
        a = a.transpose(1, 2).contiguous().view(b, t, dim)
        return self.attn.out_proj(a), value_out

    def forward(self, x, mask=None, cos_sin=None, v_first=None):
        if self.ms_conv is not None:
            x = x + self.ms_conv(x)
        h = self.ln1(x)
        value_out = v_first
        if self._modern_attention:
            a, value_out = self._modern_attn(h, mask, cos_sin, v_first)
        elif self.causal_sdpa:
            a = self._causal_attention(h)
        else:
            a, _ = self.attn(h, h, h, attn_mask=mask, need_weights=False)
        x = x + a
        if self.mlp is not None:
            x = x + self.mlp(self.ln2(x))
        if self.ttt is not None:
            x = x + self.ttt(x)
        if self.return_value:
            return x, value_out
        return x


class GatedDeltaNetBlock(nn.Module):
    """Residual block whose sequence mixer is a Gated DeltaNet layer.

    ``rmsnorm`` and ``swiglu`` reuse the modern-block helper modules so the
    linear-attention layers get the same norm/FFN upgrades as full-attention
    layers. Attention-only modern features (RoPE, QK-norm, value residual,
    gated attention) do not apply here: Gated DeltaNet already L2-normalizes
    q/k, has its own gated RMSNorm output, and exposes no full-attention value.
    """

    def __init__(self, dim: int, heads: int, ff: int,
                 causal_sdpa: bool = False, linear_attn_impl: str = "chunk",
                 linear_attn_chunk_size: int = 64,
                 linear_attn_conv_kernel: int = 4, *,
                 rmsnorm: bool = False, swiglu: bool = False):
        super().__init__()
        norm = ((lambda: RMSNorm(dim)) if rmsnorm
                else (lambda: nn.LayerNorm(dim)))
        self.ln1 = norm()
        self.attn = GatedDeltaNet(
            dim, heads, chunk_size=linear_attn_chunk_size,
            impl=linear_attn_impl, conv_kernel=linear_attn_conv_kernel)
        self.ln2 = norm()
        if swiglu:
            self.mlp = SwiGLU(dim, ff)
        else:
            self.mlp = nn.Sequential(
                nn.Linear(dim, ff), nn.GELU(), nn.Linear(ff, dim))
        self.causal_sdpa = causal_sdpa
        self.heads = heads
        self.head_dim = dim // heads

    def forward(self, x, mask=None):
        x = x + self.attn(self.ln1(x))
        x = x + self.mlp(self.ln2(x))
        return x


def parse_hybrid_layers(spec: str, layers: int) -> list[str]:
    """Parse an explicit hybrid layer spec into ``"linear"``/``"full"``.

    Accepted forms: ``"L,L,L,F"``, ``"LLLF"``, ``"L F L F"`` or long aliases
    such as ``"linear,full,linear"``. ``L`` means Gated DeltaNet linear
    attention and ``F`` means full causal attention. The spec must describe
    exactly ``layers`` layers.
    """
    if not isinstance(spec, str) or not spec.strip():
        raise ValueError("hybrid_layers spec must be a non-empty string")
    text = spec.strip().lower()
    for sep in (",", "|", ";", "/"):
        text = text.replace(sep, " ")
    tokens = text.split()
    aliases = {
        "l": "linear", "linear": "linear", "gdn": "linear",
        "delta": "linear", "gated_deltanet": "linear",
        "gated-deltanet": "linear", "f": "full", "full": "full",
        "attn": "full", "attention": "full",
    }
    joined = "".join(tokens)
    if joined and all(ch in "lf" for ch in joined):
        if len(joined) != layers:
            raise ValueError(
                f"hybrid_layers has {len(joined)} layers, expected {layers}")
        return ["linear" if ch == "l" else "full" for ch in joined]
    out = []
    for token in tokens:
        if token not in aliases:
            raise ValueError(f"unknown hybrid layer token: {token!r}")
        out.append(aliases[token])
    if len(out) != layers:
        raise ValueError(
            f"hybrid_layers has {len(out)} layers, expected {layers}")
    return out


def resolve_layer_schedule(layers: int, linear_attn_ratio: float = 0.0,
                           hybrid_layers: str | None = None) -> list[str]:
    """Return per-layer types for the dense or hybrid architecture.

    ``linear_attn_ratio`` is the fraction of layers replaced by Gated DeltaNet
    (0.0 = all full attention, the default dense path). Full-attention layers
    are placed evenly with the last layer always full when the ratio is < 1,
    e.g. 8 layers at ratio 0.75 -> L,L,L,F,L,L,L,F.
    """
    if not isinstance(layers, int) or layers < 1:
        raise ValueError("layers must be a positive integer")
    if hybrid_layers is not None and str(hybrid_layers).strip():
        return parse_hybrid_layers(str(hybrid_layers), layers)
    ratio = float(linear_attn_ratio)
    if not (0.0 <= ratio <= 1.0):
        raise ValueError("linear_attn_ratio must be in [0, 1]")
    n_linear = int(math.floor(ratio * layers + 0.5))
    n_linear = max(0, min(layers, n_linear))
    if n_linear == 0:
        return ["full"] * layers
    if n_linear == layers:
        return ["linear"] * layers
    n_full = layers - n_linear
    full_positions = {
        int(math.floor((k + 1) * layers / n_full)) - 1
        for k in range(n_full)
    }
    return ["full" if i in full_positions else "linear"
            for i in range(layers)]


class TransformerLM(nn.Module):
    """Dense decoder-only Transformer LM with opt-in research branches.

    All extensions default to off, preserving the original dense module tree,
    state-dict keys and logits:

    - ``modern_block`` / ``rope`` / ``rmsnorm`` / ``swiglu`` / ``qk_norm`` /
      ``value_residual`` / ``gated_attn`` / ``logit_softcap``: modern block.
    - ``ttt_*`` / ``memory_module``: causal TTT fast-weight memory layer.
    - ``linear_attn_*`` / ``hybrid_layers``: Gated DeltaNet hybrid attention.
    - ``modern_deltanet``: combined preset applying the modern block features
      where valid to the Gated DeltaNet hybrid (default 3:1 L,L,L,F schedule).
    - ``speedrun_tricks`` / ``smear_gate`` / ``unet_skips`` / ``bigram_hash``:
      modded-nanogpt style speedrun architectural tricks.
    - ``depth_mix``: opt-in learned cross-layer residual mixing
      (``none`` default, ``static_vec`` per-channel pair weights, or
      ``dynamic_scalar`` per-token scalar gates). Zero-initialized so the model
      is exactly the baseline at step 0.
    - ``qk_conv``: opt-in causal depthwise short conv (kernel 4) on projected
      q/k/v inside modern attention (``none`` default/off, ``qkv`` conv on
      q,k,v, ``qk`` conv on q,k only). Applied after the qkv projection/chunk
      and before head reshape, RoPE and QK-norm; zero-initialized without RNG
      use; 3D depthwise weights stay on AdamW. Requires the full modern block
      preset, causal SDPA and dense full-attention layers with no TTT,
      speedrun or hybrid flags.
    - ``ms_conv``: opt-in multi-scale causal depthwise conv residual before
      each full-attention block (``none`` default/off, ``3scale`` dilations
      1/2/4, ``local`` dilation 1 only; kernel 4, zero-initialized).
    """

    DEPTH_MIX_CHOICES = ("none", "static_vec", "dynamic_scalar")

    _BIGRAM_P1 = 1000003
    _BIGRAM_P2 = 1000033

    def __init__(self, vocab: int, dim: int = 512, layers: int = 5,
                 heads: int = 8, ff: int = 2048, max_seq: int = 512,
                 causal_sdpa: bool = False,
                 ttt_layers: str | list[int] | tuple[int, ...] | None = None,
                 ttt_every: int = 0, ttt_mode: str = "residual",
                 ttt_chunk: int = 32, ttt_heads: int | None = None,
                 ttt_eps: float = 1e-6,
                 ttt_learnable_init: bool = True,
                 memory_module: str | None = None,
                 linear_attn_ratio: float = 0.0,
                 hybrid_layers: str | None = None,
                 linear_attn_impl: str = "chunk",
                 linear_attn_chunk_size: int = 64,
                 linear_attn_conv_kernel: int = 4,
                 speedrun_tricks: bool = False,
                 smear_gate: bool = False, unet_skips: bool = False,
                 bigram_hash: bool = False, bigram_buckets: int = 2048,
                 *, rope: bool = False, rmsnorm: bool = False,
                 swiglu: bool = False, qk_norm: bool = False,
                 value_residual: bool = False, gated_attn: bool = False,
                 logit_softcap: float = 0.0,
                 modern_block: bool = False,
                 modern_deltanet: bool = False,
                 depth_mix: str | None = None,
                 qk_conv: str = "none",
                 ms_conv: str = "none"):
        super().__init__()
        if logit_softcap < 0:
            raise ValueError("logit_softcap must be >= 0")
        depth_mix_explicit = depth_mix is not None
        if depth_mix is None:
            depth_mix = "none"
        if depth_mix not in self.DEPTH_MIX_CHOICES:
            raise ValueError(
                "depth_mix must be 'none', 'static_vec' or 'dynamic_scalar'")
        if not isinstance(qk_conv, str) or qk_conv not in QK_CONV_MODES:
            raise ValueError(
                f"qk_conv must be one of {list(QK_CONV_MODES)}, "
                f"got {qk_conv!r}")
        if ms_conv not in MS_CONV_DILATIONS:
            raise ValueError(
                f"ms_conv must be one of {sorted(MS_CONV_DILATIONS)}, "
                f"got {ms_conv!r}")
        if modern_deltanet:
            modern_block = True
            if (not (isinstance(hybrid_layers, str)
                     and hybrid_layers.strip())
                    and float(linear_attn_ratio) == 0.0):
                # Combined preset default: confirmed 3:1 linear:full schedule.
                linear_attn_ratio = 0.75
        if modern_block:
            rope = rmsnorm = swiglu = True
            qk_norm = value_residual = gated_attn = True
        if ttt_mode not in {"residual", "replace_ffn"}:
            raise ValueError(
                "ttt_mode must be 'residual' or 'replace_ffn'")
        if memory_module not in (None, "none", "ttt"):
            raise ValueError("memory_module must be None, 'none' or 'ttt'")
        if linear_attn_impl not in ("chunk", "recurrent"):
            raise ValueError(
                "linear_attn_impl must be 'chunk' or 'recurrent'")
        if speedrun_tricks:
            smear_gate = unet_skips = bigram_hash = True
        if int(bigram_buckets) <= 0:
            raise ValueError("bigram_buckets must be > 0")
        from atomzero.ttt_memory import resolve_ttt_layers

        selected = resolve_ttt_layers(ttt_layers, layers, ttt_every)
        if memory_module == "ttt" and not selected:
            selected = list(range(layers))
        if ttt_heads is None:
            ttt_heads = heads
        ttt_heads = int(ttt_heads)
        if selected:
            if ttt_heads <= 0 or dim % ttt_heads != 0:
                raise ValueError(
                    f"dim ({dim}) must be divisible by ttt_heads ({ttt_heads})")
            if ttt_chunk <= 0:
                raise ValueError("ttt_chunk must be positive")
            self.ttt_config = {
                "enabled": True,
                "layers": list(selected),
                "mode": ttt_mode,
                "chunk": int(ttt_chunk),
                "heads": ttt_heads,
                "eps": float(ttt_eps),
                "learnable_init": bool(ttt_learnable_init),
            }
        else:
            self.ttt_config = {"enabled": False}

        layer_types = resolve_layer_schedule(
            layers, linear_attn_ratio=linear_attn_ratio,
            hybrid_layers=hybrid_layers)
        if ms_conv != "none" and any(t != "full" for t in layer_types):
            raise ValueError(
                "ms_conv is only supported on full-attention blocks; "
                f"layer_types={layer_types}")
        if selected:
            linear_selected = [idx for idx in selected
                               if layer_types[idx] == "linear"]
            if linear_selected:
                raise ValueError(
                    "TTT memory is only supported on full-attention layers; "
                    f"selected linear GatedDeltaNet layers: {linear_selected}")
        if qk_conv != "none":
            if modern_deltanet:
                raise ValueError(
                    "qk_conv is not supported with modern_deltanet")
            if any(t != "full" for t in layer_types):
                raise ValueError(
                    "qk_conv is only supported on full-attention layers; "
                    f"layer_types={layer_types}")
            if selected:
                raise ValueError(
                    "qk_conv is not supported with TTT memory layers: "
                    f"selected={list(selected)}")
            if ttt_mode != "residual" or memory_module not in (None, "none",
                                                               "ttt"):
                raise ValueError(
                    "qk_conv is not supported with TTT memory flags")
            if (speedrun_tricks or smear_gate or unet_skips or bigram_hash):
                raise ValueError(
                    "qk_conv is not supported with speedrun trick flags")
            if not (rope and rmsnorm and swiglu and qk_norm and value_residual
                    and gated_attn):
                raise ValueError(
                    "qk_conv requires the full modern block preset "
                    "(rope, rmsnorm, swiglu, qk_norm, value_residual, "
                    "gated_attn)")
            if not causal_sdpa:
                raise ValueError("qk_conv requires causal_sdpa=True")

        self.vocab = vocab
        self.dim = dim
        self.layers = layers
        self.heads = heads
        self.ff = ff
        self.max_seq = max_seq
        self.causal_sdpa = causal_sdpa
        self.modern_block = bool(modern_block)
        self.modern_deltanet = bool(modern_deltanet)
        self.depth_mix = str(depth_mix)
        self._serialize_depth_mix = bool(depth_mix_explicit)
        self.qk_conv = str(qk_conv)
        self.qk_conv_kernel = QK_CONV_KERNEL
        self.qk_conv_placement = QK_CONV_PLACEMENT
        self.ms_conv = str(ms_conv)
        self.ms_conv_dilations = list(MS_CONV_DILATIONS[self.ms_conv])
        self.ms_conv_kernel = MS_CONV_KERNEL
        self._serialize_ms_conv = False
        self.rope = bool(rope)
        self.rmsnorm = bool(rmsnorm)
        self.swiglu = bool(swiglu)
        self.qk_norm = bool(qk_norm)
        self.value_residual = bool(value_residual)
        self.gated_attn = bool(gated_attn)
        self.logit_softcap = float(logit_softcap)
        self.linear_attn_ratio = float(linear_attn_ratio)
        self.hybrid_layers = hybrid_layers
        self.linear_attn_impl = linear_attn_impl
        self.linear_attn_chunk_size = int(linear_attn_chunk_size)
        self.linear_attn_conv_kernel = int(linear_attn_conv_kernel)
        self.layer_types = layer_types
        self.speedrun_tricks = bool(speedrun_tricks)
        self.use_smear_gate = bool(smear_gate)
        self.use_unet_skips = bool(unet_skips)
        self.use_bigram_hash = bool(bigram_hash)
        self.bigram_buckets = int(bigram_buckets)
        self.tok = nn.Embedding(vocab, dim)
        if not self.rope:
            self.pos = nn.Embedding(max_seq, dim)
        # Zero-init gate: x + 0 * x_prev is exactly the baseline embedding.
        self.smear_gate = (nn.Parameter(torch.zeros(dim))
                           if self.use_smear_gate else None)
        # Symmetric U-Net skips: encoder layer i -> decoder layer L-1-i.
        pairs = layers // 2
        self.skip_weights = (
            nn.Parameter(torch.zeros(pairs, dim))
            if self.use_unet_skips and pairs > 0 else None)
        self.bigram_embed = (
            nn.Embedding(int(bigram_buckets), dim)
            if self.use_bigram_hash else None)
        blocks = []
        replace_ffn = ttt_mode == "replace_ffn" and bool(selected)
        full_seen = 0
        for idx, layer_type in enumerate(layer_types):
            if layer_type == "linear":
                blocks.append(GatedDeltaNetBlock(
                    dim, heads, ff, causal_sdpa=causal_sdpa,
                    linear_attn_impl=linear_attn_impl,
                    linear_attn_chunk_size=self.linear_attn_chunk_size,
                    linear_attn_conv_kernel=self.linear_attn_conv_kernel,
                    rmsnorm=self.rmsnorm, swiglu=self.swiglu))
                continue
            layer_selected = idx in selected
            blocks.append(Block(
                dim, heads, ff, causal_sdpa,
                ttt_config=None,
                replace_ffn=replace_ffn and layer_selected,
                rope=self.rope, rmsnorm=self.rmsnorm, swiglu=self.swiglu,
                qk_norm=self.qk_norm, gated_attn=self.gated_attn,
                capture_value=self.value_residual and full_seen == 0,
                use_value_residual=self.value_residual and full_seen > 0,
                qk_conv=self.qk_conv,
                ms_conv=self.ms_conv))
            full_seen += 1
        self.blocks = nn.ModuleList(blocks)
        self.ln = RMSNorm(dim) if self.rmsnorm else nn.LayerNorm(dim)
        self.head = nn.Linear(dim, vocab, bias=False)
        self.head.weight = self.tok.weight
        self.apply(self._init)
        # Cross-layer residual mixing parameters are created after the shared
        # initialization (and with the RNG state restored) so control and
        # zero-init depth-mix arms start from identical shared weights/RNG.
        self.depth_mix_static = None
        self.depth_mix_dynamic = None
        if self.depth_mix != "none" and layers >= 2:
            pairs = layers * (layers - 1) // 2
            if self.depth_mix == "static_vec":
                self.depth_mix_static = nn.Parameter(
                    torch.zeros(pairs, dim))
            else:
                rng_state = torch.get_rng_state()
                try:
                    self.depth_mix_dynamic = nn.ModuleList([
                        nn.Linear(dim, idx) for idx in range(1, layers)])
                finally:
                    torch.set_rng_state(rng_state)
                for layer in self.depth_mix_dynamic:
                    nn.init.zeros_(layer.weight)
                    if layer.bias is not None:
                        nn.init.zeros_(layer.bias)
        if selected:
            # Attach residual TTT modules only after the control trunk has
            # been constructed and initialized, with the RNG state restored
            # around attachment. The trunk therefore consumes identical init
            # draws and leaves the same post-construction RNG state as the
            # default-off control for a given geometry/seed; TTT parameters
            # keep the same init distributions (normal 0.02 linear weights,
            # zero init_state, gate/beta biases reset to -2.0).
            from atomzero.ttt_memory import TTTLinearMemory
            ttt_rng_state = torch.get_rng_state()
            try:
                for idx in selected:
                    cfg = dict(self.ttt_config)
                    cfg.pop("layers", None)
                    branch = TTTLinearMemory(
                        dim, heads=int(cfg["heads"]),
                        chunk_size=int(cfg["chunk"]),
                        eps=float(cfg.get("eps", 1e-6)),
                        learnable_init=bool(cfg.get("learnable_init", True)))
                    branch.apply(self._init)
                    branch.reset_bias_()
                    self.blocks[idx].ttt = branch
            finally:
                torch.set_rng_state(ttt_rng_state)

    @classmethod
    def from_config(cls, config: dict) -> "TransformerLM":
        """Build a model from a checkpoint config dict.

        Legacy dense configs (without opt-in keys) produce the exact dense
        architecture; opt-in keys reconstruct TTT memory, Gated DeltaNet
        hybrid layers, speedrun tricks, modern-block features, the
        attention-internal qk conv (``qk_conv`` with kernel/placement
        validation; absent keys mean default-off ``none``) and multi-scale
        causal conv (``ms_conv`` with ``ms_conv_dilations`` / kernel checks).
        """
        kwargs: dict = {}
        ttt = config.get("ttt") or {}
        if ttt and ttt.get("enabled", True):
            kwargs.update(
                ttt_layers=list(ttt.get("layers", [])),
                ttt_mode=ttt.get("mode", "residual"),
                ttt_chunk=int(ttt.get("chunk", 32)),
                ttt_heads=ttt.get("heads"),
                ttt_eps=float(ttt.get("eps", 1e-6)),
                ttt_learnable_init=bool(ttt.get("learnable_init", True)),
            )
        hybrid_layers = config.get("hybrid_layers")
        if hybrid_layers in (None, ""):
            if ("linear_attn_ratio" not in config
                    and config.get("layer_types")):
                layer_types = list(config["layer_types"])
                hybrid_layers = "".join(
                    "L" if t == "linear" else "F" for t in layer_types)
        qk_conv = config.get("qk_conv", "none")
        if not isinstance(qk_conv, str) or qk_conv not in QK_CONV_MODES:
            raise ValueError(f"invalid checkpoint qk_conv {qk_conv!r}")
        if "qk_conv_kernel" in config:
            kernel = config.get("qk_conv_kernel")
            if isinstance(kernel, bool) or not isinstance(kernel, (int, str)):
                raise ValueError(
                    f"checkpoint qk_conv_kernel {kernel!r} expected "
                    f"{QK_CONV_KERNEL}")
            try:
                kernel_int = int(kernel)
            except (TypeError, ValueError):
                raise ValueError(
                    f"checkpoint qk_conv_kernel {kernel!r} expected "
                    f"{QK_CONV_KERNEL}") from None
            if kernel_int != QK_CONV_KERNEL:
                raise ValueError(
                    f"checkpoint qk_conv_kernel {kernel!r} expected "
                    f"{QK_CONV_KERNEL}")
        if "qk_conv_placement" in config:
            placement = config.get("qk_conv_placement")
            if placement != QK_CONV_PLACEMENT:
                raise ValueError(
                    f"checkpoint qk_conv_placement {placement!r} expected "
                    f"{QK_CONV_PLACEMENT!r}")
        ms_conv = config.get("ms_conv", "none")
        if ms_conv not in MS_CONV_DILATIONS:
            raise ValueError(
                f"invalid checkpoint ms_conv {ms_conv!r}")
        if "ms_conv_dilations" in config:
            dilations = config.get("ms_conv_dilations")
            want = list(MS_CONV_DILATIONS[ms_conv])
            if (not isinstance(dilations, (list, tuple))
                    or [int(x) for x in dilations] != want):
                raise ValueError(
                    f"checkpoint ms_conv_dilations {dilations!r} does not "
                    f"match ms_conv {ms_conv!r} expected {want!r}")
        if "ms_conv_kernel" in config:
            if int(config.get("ms_conv_kernel")) != MS_CONV_KERNEL:
                raise ValueError(
                    f"checkpoint ms_conv_kernel {config.get('ms_conv_kernel')!r} "
                    f"expected {MS_CONV_KERNEL}")
        model = cls(
            int(config["vocab"]), int(config["dim"]), int(config["layers"]),
            int(config["heads"]), int(config["ff"]),
            max_seq=int(config.get("max_seq", 512)),
            causal_sdpa=bool(config.get("causal_sdpa", False)),
            linear_attn_ratio=float(config.get("linear_attn_ratio", 0.0)),
            hybrid_layers=hybrid_layers,
            linear_attn_impl=str(config.get("linear_attn_impl", "chunk")),
            linear_attn_chunk_size=int(config.get("linear_attn_chunk_size", 64)),
            linear_attn_conv_kernel=int(config.get("linear_attn_conv_kernel", 4)),
            speedrun_tricks=bool(config.get("speedrun_tricks", False)),
            smear_gate=bool(config.get("smear_gate", False)),
            unet_skips=bool(config.get("unet_skips", False)),
            bigram_hash=bool(config.get("bigram_hash", False)),
            bigram_buckets=int(config.get("bigram_buckets", 2048)),
            rope=bool(config.get("rope", False)),
            rmsnorm=bool(config.get("rmsnorm", False)),
            swiglu=bool(config.get("swiglu", False)),
            qk_norm=bool(config.get("qk_norm", False)),
            value_residual=bool(config.get("value_residual", False)),
            gated_attn=bool(config.get("gated_attn", False)),
            logit_softcap=float(config.get("logit_softcap", 0.0)),
            modern_block=bool(config.get("modern_block", False)),
            modern_deltanet=bool(config.get("modern_deltanet", False)),
            depth_mix=str(config.get("depth_mix", "none")),
            qk_conv=qk_conv,
            ms_conv=ms_conv,
            **kwargs)
        model._serialize_depth_mix = "depth_mix" in config
        model._serialize_ms_conv = "ms_conv" in config
        return model

    def config_dict(self) -> dict:
        """Config dict sufficient to rebuild this model and its state dict.

        Default-off ``qk_conv`` and ``ms_conv`` add no keys, so the control
        config and checkpoint remain bit-identical to the pre-feature baseline.
        Enabled modes serialize ``qk_conv``, ``qk_conv_kernel``,
        ``qk_conv_placement`` and ``ms_conv``, ``ms_conv_dilations``,
        ``ms_conv_kernel`` respectively. A default-off ``ms_conv`` key is kept
        when it was present in the source config (roundtrip compatibility with
        frozen package config subsets).
        """
        cfg = {
            "vocab": self.vocab,
            "dim": self.dim,
            "layers": self.layers,
            "heads": self.heads,
            "ff": self.ff,
            "max_seq": self.max_seq,
            "causal_sdpa": self.causal_sdpa,
            "modern_block": self.modern_block,
            "modern_deltanet": self.modern_deltanet,
            "rope": self.rope,
            "rmsnorm": self.rmsnorm,
            "swiglu": self.swiglu,
            "qk_norm": self.qk_norm,
            "value_residual": self.value_residual,
            "gated_attn": self.gated_attn,
            "logit_softcap": self.logit_softcap,
            "linear_attn_ratio": self.linear_attn_ratio,
            "hybrid_layers": self.hybrid_layers,
            "linear_attn_impl": self.linear_attn_impl,
            "linear_attn_chunk_size": self.linear_attn_chunk_size,
            "linear_attn_conv_kernel": self.linear_attn_conv_kernel,
            "layer_types": list(self.layer_types),
            "ttt": self.ttt_config,
            "speedrun_tricks": self.speedrun_tricks,
            "smear_gate": self.use_smear_gate,
            "unet_skips": self.use_unet_skips,
            "bigram_hash": self.use_bigram_hash,
            "bigram_buckets": self.bigram_buckets,
        }
        if getattr(self, "_serialize_depth_mix", self.depth_mix != "none"):
            cfg["depth_mix"] = self.depth_mix
        if self.qk_conv != "none":
            cfg["qk_conv"] = self.qk_conv
            cfg["qk_conv_kernel"] = self.qk_conv_kernel
            cfg["qk_conv_placement"] = self.qk_conv_placement
        if self.ms_conv != "none" or self._serialize_ms_conv:
            cfg["ms_conv"] = self.ms_conv
            cfg["ms_conv_dilations"] = list(self.ms_conv_dilations)
            cfg["ms_conv_kernel"] = self.ms_conv_kernel
        return _ConfigDict(cfg)

    def architecture_config(self) -> dict:
        return self.config_dict()

    @staticmethod
    def _init(module):
        if isinstance(module, nn.Linear):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if module.bias is not None:
                if not getattr(module, "_preserve_bias", False):
                    nn.init.zeros_(module.bias)
        elif isinstance(module, nn.Embedding):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)

    @property
    def uses_modern_block(self) -> bool:
        return any(getattr(self, name) for name in MODERN_BLOCK_FEATURES)

    @property
    def uses_hybrid(self) -> bool:
        return any(t == "linear" for t in self.layer_types)

    @property
    def uses_speedrun_tricks(self) -> bool:
        return (self.use_smear_gate or self.use_unet_skips
                or self.use_bigram_hash)

    def bigram_ids(self, x: torch.Tensor) -> torch.Tensor:
        """Causal hashed bigram bucket ids for ``(batch, seq)`` token ids.

        Position ``t`` hashes ``(x[t-1], x[t])``; position 0 uses the
        out-of-vocabulary sentinel ``vocab`` as its previous token.
        """
        prev = torch.cat(
            (torch.full_like(x[:, :1], self.vocab), x[:, :-1]), dim=1)
        mixed = ((prev * self._BIGRAM_P1) ^ (x * self._BIGRAM_P2))
        return mixed % self.bigram_buckets

    def rope_tables(self, seq_len: int, device, dtype):
        return _rope_tables(seq_len, self.dim // self.heads, device, dtype)

    def attention_mask(self, t: int, device, dtype):
        if self.causal_sdpa:
            return None
        return torch.triu(
            torch.full((t, t), float("-inf"), device=device, dtype=dtype),
            diagonal=1)

    def apply_logit_softcap(self, logits: torch.Tensor) -> torch.Tensor:
        if self.logit_softcap > 0:
            cap = self.logit_softcap
            return cap * torch.tanh(logits / cap)
        return logits

    def embed(self, x: torch.Tensor) -> torch.Tensor:
        h = self.tok(x)
        if self.use_bigram_hash:
            h = h + self.bigram_embed(self.bigram_ids(x))
        if self.use_smear_gate:
            prev = torch.cat(
                (h.new_zeros((h.shape[0], 1, h.shape[2])), h[:, :-1]),
                dim=1)
            h = h + self.smear_gate * prev
        # Positional embedding is added after the token-level tricks so they
        # only mix token embeddings; RoPE replaces learned positions.
        if not self.rope:
            pos = torch.arange(x.shape[1], device=x.device)
            h = h + self.pos(pos)[None, :, :]
        return h

    def init_depth_states(self, h: torch.Tensor) -> list[torch.Tensor] | None:
        """Start the residual-state cache with x_0 = embedding (or None)."""
        if getattr(self, "depth_mix", "none") == "none":
            return None
        return [h]

    def apply_depth_mix(self, h: torch.Tensor,
                        states: list[torch.Tensor] | None,
                        idx: int) -> torch.Tensor:
        """Mix prior stored states x_0..x_{idx-1} into x_idx before block idx.

        ``states`` holds [x_0, ..., x_idx] at target block entry; only the
        prior states ``states[:idx]`` are read, and none are overwritten. Both
        variants are zero-initialized, so at init the mix is exactly zero.
        """
        if states is None or idx <= 0 or idx >= len(states):
            return h
        prior = states[:idx]
        if self.depth_mix == "static_vec":
            if self.depth_mix_static is None:
                return h
            offset = idx * (idx - 1) // 2
            weights = self.depth_mix_static[offset:offset + idx]
            mixed = h
            for j, state in enumerate(prior):
                # weights[j] (dim,) broadcasts over (batch, seq, dim).
                mixed = mixed + weights[j] * state
            return mixed
        if self.depth_mix == "dynamic_scalar":
            if self.depth_mix_dynamic is None:
                return h
            # Per-token scalar gate for each prior state, computed from the
            # current hidden at target block entry (zero-init -> gates 0).
            gates = self.depth_mix_dynamic[idx - 1](h)
            mixed = h
            for j, state in enumerate(prior):
                mixed = mixed + gates[..., j:j + 1] * state
            return mixed
        return h

    def push_depth_state(self, states: list[torch.Tensor] | None,
                         h: torch.Tensor) -> None:
        if states is not None:
            states.append(h)

    def _forward_hidden(self, x):
        """Shared trunk computation; returns the final normalized hidden."""
        b, t = x.shape
        h = self.embed(x)
        cos_sin = (self.rope_tables(t, x.device, h.dtype)
                   if self.rope else None)
        mask = self.attention_mask(t, x.device, h.dtype)
        pairs = len(self.blocks) // 2
        encoder_cache = {}
        v_first = None
        depth_states = self.init_depth_states(h)
        for idx, block in enumerate(self.blocks):
            if depth_states is not None and idx >= 1:
                # Store x_idx (hidden after previous block) without
                # overwriting it when the block input is mixed below.
                self.push_depth_state(depth_states, h)
            if (self.use_unet_skips and self.skip_weights is not None
                    and idx >= len(self.blocks) - pairs):
                pair = len(self.blocks) - 1 - idx
                h = h + self.skip_weights[pair] * encoder_cache[pair]
            h = self.apply_depth_mix(h, depth_states, idx)
            if isinstance(block, GatedDeltaNetBlock):
                h = block(h, mask)
            elif self.value_residual:
                h, v_first = block(h, mask, cos_sin=cos_sin,
                                   v_first=v_first)
            else:
                h = block(h, mask, cos_sin=cos_sin)
            if (self.use_unet_skips and self.skip_weights is not None
                    and idx < pairs):
                encoder_cache[idx] = h
        return self.ln(h)

    def forward(self, x):
        return self.apply_logit_softcap(self.head(self._forward_hidden(x)))

    def forward_with_hidden(self, x):
        """Return ``(logits, h_final_pre_head)`` sharing ``forward`` math.

        ``h_final_pre_head`` is the final normalized hidden state
        ``model.ln(trunk(x))`` fed to the tied LM head; ``logits`` are
        bit-identical to ``forward(x)``.  No parameters or state_dict keys
        are added.
        """
        h_final = self._forward_hidden(x)
        return self.apply_logit_softcap(self.head(h_final)), h_final


def transformer_from_config(config: dict) -> TransformerLM:
    """Build a TransformerLM from a checkpoint config (legacy configs OK)."""
    return TransformerLM.from_config(config)



@torch.no_grad()
def generate(model, tok, prompt: str, max_new: int = 80,
             temperature: float = 0.8, top_k: int = 40,
             repetition_penalty: float = 1.1, banned_ids=(),
             device=None) -> tuple[str, str]:
    import math

    if (isinstance(repetition_penalty, bool)
            or not isinstance(repetition_penalty, (int, float))
            or not math.isfinite(float(repetition_penalty))
            or repetition_penalty <= 0):
        raise ValueError(
            "repetition_penalty must be a finite number greater than 0")
    dev = device or next(model.parameters()).device
    model.eval()
    end_id = tok.token_to_id("<|end|>")
    user_id = tok.token_to_id("<|user|>")
    assistant_id = tok.token_to_id("<|assistant|>")
    prompt_ids = tok.encode(prompt).ids
    ids = list(prompt_ids)
    seen = set(ids)
    stop = "max"
    for _ in range(max_new):
        x = torch.tensor([ids[-model.max_seq:]], device=dev)
        logits = model(x)[0, -1].float().clone()
        if banned_ids:
            logits[list(banned_ids)] = float("-inf")
        if repetition_penalty != 1.0:
            for tid in seen:
                if logits[tid] > 0:
                    logits[tid] /= repetition_penalty
                else:
                    logits[tid] *= repetition_penalty
        logits = logits / max(temperature, 1e-5)
        if top_k > 0:
            k = min(top_k, logits.numel())
            vals, idx = torch.topk(logits, k)
            logits = torch.full_like(logits, float("-inf"))
            logits[idx] = vals
        probs = torch.softmax(logits, dim=-1)
        nxt = int(torch.multinomial(probs, 1).item())
        if nxt == end_id:
            stop = "end"
            break
        if nxt in (user_id, assistant_id):
            stop = "tag"
            break
        ids.append(nxt)
        seen.add(nxt)
    text = tok.decode(ids[len(prompt_ids):], skip_special_tokens=False)
    return text.strip(), stop
