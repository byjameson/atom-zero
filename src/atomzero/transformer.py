"""Small transformer LM and generation helpers for the chat product."""
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F

MODERN_BLOCK_FEATURES = (
    "rope", "rmsnorm", "swiglu", "qk_norm", "value_residual", "gated_attn")


class RMSNorm(nn.Module):
    """Root-mean-square layer norm (no mean subtraction, no bias)."""

    def __init__(self, dim: int, eps: float = 1e-6):
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(dim))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        xf = x.float()
        y = xf * torch.rsqrt(xf.pow(2).mean(dim=-1, keepdim=True) + self.eps)
        return y.to(x.dtype) * self.weight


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


def _apply_rope(x: torch.Tensor, cos: torch.Tensor,
                sin: torch.Tensor) -> torch.Tensor:
    """Rotate split-half pairs of x shaped (batch, heads, seq, head_dim)."""
    half = x.shape[-1] // 2
    x1, x2 = x[..., :half], x[..., half:]
    return torch.cat((x1 * cos - x2 * sin, x2 * cos + x1 * sin), dim=-1)


class Block(nn.Module):
    def __init__(self, dim: int, heads: int, ff: int,
                 causal_sdpa: bool = False, *, rope: bool = False,
                 rmsnorm: bool = False, swiglu: bool = False,
                 qk_norm: bool = False, gated_attn: bool = False,
                 capture_value: bool = False,
                 use_value_residual: bool = False):
        super().__init__()
        norm = ((lambda: RMSNorm(dim)) if rmsnorm
                else (lambda: nn.LayerNorm(dim)))
        self.ln1 = norm()
        self.attn = nn.MultiheadAttention(dim, heads, batch_first=True)
        self.ln2 = norm()
        if swiglu:
            self.mlp = SwiGLU(dim, ff)
        else:
            self.mlp = nn.Sequential(
                nn.Linear(dim, ff), nn.GELU(), nn.Linear(ff, dim))
        self.causal_sdpa = causal_sdpa
        self.heads = heads
        self.head_dim = dim // heads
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
        q = q.view(b, t, self.heads, self.head_dim).transpose(1, 2)
        k = k.view(b, t, self.heads, self.head_dim).transpose(1, 2)
        v = v.view(b, t, self.heads, self.head_dim).transpose(1, 2)
        if self.use_rope:
            cos, sin = cos_sin
            q = _apply_rope(q, cos, sin)
            k = _apply_rope(k, cos, sin)
        if self.qk_norm:
            q = self.q_norm(q)
            k = self.k_norm(k)
        value_out = v_first
        if self.capture_value:
            value_out = v
        if self.use_value_residual:
            gate = self.value_gate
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
        h = self.ln1(x)
        value_out = v_first
        if self._modern_attention:
            a, value_out = self._modern_attn(h, mask, cos_sin, v_first)
        elif self.causal_sdpa:
            a = self._causal_attention(h)
        else:
            a, _ = self.attn(h, h, h, attn_mask=mask, need_weights=False)
        x = x + a
        x = x + self.mlp(self.ln2(x))
        if self.return_value:
            return x, value_out
        return x


class TransformerLM(nn.Module):
    def __init__(self, vocab: int, dim: int = 512, layers: int = 5,
                 heads: int = 8, ff: int = 2048, max_seq: int = 512,
                 causal_sdpa: bool = False, *, rope: bool = False,
                 rmsnorm: bool = False, swiglu: bool = False,
                 qk_norm: bool = False, value_residual: bool = False,
                 gated_attn: bool = False, logit_softcap: float = 0.0,
                 modern_block: bool = False):
        super().__init__()
        if logit_softcap < 0:
            raise ValueError("logit_softcap must be >= 0")
        if modern_block:
            rope = rmsnorm = swiglu = True
            qk_norm = value_residual = gated_attn = True
        self.vocab = vocab
        self.max_seq = max_seq
        self.causal_sdpa = causal_sdpa
        self.dim = dim
        self.layers = layers
        self.heads = heads
        self.ff = ff
        self.modern_block = bool(modern_block)
        self.rope = bool(rope)
        self.rmsnorm = bool(rmsnorm)
        self.swiglu = bool(swiglu)
        self.qk_norm = bool(qk_norm)
        self.value_residual = bool(value_residual)
        self.gated_attn = bool(gated_attn)
        self.logit_softcap = float(logit_softcap)
        self.tok = nn.Embedding(vocab, dim)
        if not self.rope:
            self.pos = nn.Embedding(max_seq, dim)
        self.blocks = nn.ModuleList([
            Block(
                dim, heads, ff, causal_sdpa, rope=self.rope,
                rmsnorm=self.rmsnorm, swiglu=self.swiglu,
                qk_norm=self.qk_norm, gated_attn=self.gated_attn,
                capture_value=self.value_residual and i == 0,
                use_value_residual=self.value_residual and i > 0)
            for i in range(layers)])
        self.ln = RMSNorm(dim) if self.rmsnorm else nn.LayerNorm(dim)
        self.head = nn.Linear(dim, vocab, bias=False)
        self.head.weight = self.tok.weight
        self.apply(self._init)

    @staticmethod
    def _init(module):
        if isinstance(module, nn.Linear):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if module.bias is not None:
                nn.init.zeros_(module.bias)
        elif isinstance(module, nn.Embedding):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)

    @property
    def uses_modern_block(self) -> bool:
        return any(getattr(self, name) for name in MODERN_BLOCK_FEATURES)

    def config_dict(self) -> dict:
        return {
            "vocab": self.vocab, "dim": self.dim, "layers": self.layers,
            "heads": self.heads, "ff": self.ff, "max_seq": self.max_seq,
            "causal_sdpa": self.causal_sdpa,
            "modern_block": self.modern_block,
            "rope": self.rope, "rmsnorm": self.rmsnorm,
            "swiglu": self.swiglu, "qk_norm": self.qk_norm,
            "value_residual": self.value_residual,
            "gated_attn": self.gated_attn,
            "logit_softcap": self.logit_softcap,
        }

    def embed(self, x: torch.Tensor) -> torch.Tensor:
        h = self.tok(x)
        if not self.rope:
            pos = torch.arange(x.shape[1], device=x.device)
            h = h + self.pos(pos)[None, :, :]
        return h

    def rope_tables(self, seq_len: int, device, dtype):
        return _rope_tables(seq_len, self.blocks[0].head_dim, device, dtype)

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

    def forward(self, x):
        b, t = x.shape
        h = self.embed(x)
        cos_sin = (self.rope_tables(t, x.device, h.dtype)
                   if self.rope else None)
        mask = self.attention_mask(t, x.device, h.dtype)
        if self.value_residual:
            v_first = None
            for block in self.blocks:
                h, v_first = block(h, mask, cos_sin=cos_sin,
                                   v_first=v_first)
        else:
            for block in self.blocks:
                h = block(h, mask, cos_sin=cos_sin)
        return self.apply_logit_softcap(self.head(self.ln(h)))


def transformer_from_config(config: dict) -> TransformerLM:
    """Build a TransformerLM from a checkpoint config (legacy configs OK)."""
    return TransformerLM(
        int(config["vocab"]), int(config["dim"]), int(config["layers"]),
        int(config["heads"]), int(config["ff"]),
        max_seq=int(config.get("max_seq", 512)),
        causal_sdpa=bool(config.get("causal_sdpa", False)),
        rope=bool(config.get("rope", False)),
        rmsnorm=bool(config.get("rmsnorm", False)),
        swiglu=bool(config.get("swiglu", False)),
        qk_norm=bool(config.get("qk_norm", False)),
        value_residual=bool(config.get("value_residual", False)),
        gated_attn=bool(config.get("gated_attn", False)),
        logit_softcap=float(config.get("logit_softcap", 0.0)),
        modern_block=bool(config.get("modern_block", False)))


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
