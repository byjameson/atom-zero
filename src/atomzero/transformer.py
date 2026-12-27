"""Small transformer LM and generation helpers for the chat product."""
from __future__ import annotations

import math

import torch
import torch.nn as nn

from atomzero.gated_deltanet import GatedDeltaNet


class Block(nn.Module):
    def __init__(self, dim: int, heads: int, ff: int,
                 causal_sdpa: bool = False, ttt_config: dict | None = None,
                 replace_ffn: bool = False):
        super().__init__()
        self.ln1 = nn.LayerNorm(dim)
        self.attn = nn.MultiheadAttention(dim, heads, batch_first=True)
        if not replace_ffn:
            self.ln2 = nn.LayerNorm(dim)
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

    def forward(self, x, mask=None):
        h = self.ln1(x)
        if self.causal_sdpa:
            a = self._causal_attention(h)
        else:
            a, _ = self.attn(h, h, h, attn_mask=mask, need_weights=False)
        x = x + a
        if self.mlp is not None:
            x = x + self.mlp(self.ln2(x))
        if self.ttt is not None:
            x = x + self.ttt(x)
        return x


class GatedDeltaNetBlock(nn.Module):
    """Residual block whose sequence mixer is a Gated DeltaNet layer."""

    def __init__(self, dim: int, heads: int, ff: int,
                 causal_sdpa: bool = False, linear_attn_impl: str = "chunk",
                 linear_attn_chunk_size: int = 64,
                 linear_attn_conv_kernel: int = 4):
        super().__init__()
        self.ln1 = nn.LayerNorm(dim)
        self.attn = GatedDeltaNet(
            dim, heads, chunk_size=linear_attn_chunk_size,
            impl=linear_attn_impl, conv_kernel=linear_attn_conv_kernel)
        self.ln2 = nn.LayerNorm(dim)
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
                 linear_attn_conv_kernel: int = 4):
        super().__init__()
        if ttt_mode not in {"residual", "replace_ffn"}:
            raise ValueError(
                "ttt_mode must be 'residual' or 'replace_ffn'")
        if memory_module not in (None, "none", "ttt"):
            raise ValueError("memory_module must be None, 'none' or 'ttt'")
        if linear_attn_impl not in ("chunk", "recurrent"):
            raise ValueError(
                "linear_attn_impl must be 'chunk' or 'recurrent'")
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
        if selected:
            linear_selected = [idx for idx in selected
                               if layer_types[idx] == "linear"]
            if linear_selected:
                raise ValueError(
                    "TTT memory is only supported on full-attention layers; "
                    f"selected linear GatedDeltaNet layers: {linear_selected}")

        self.vocab = vocab
        self.dim = dim
        self.layers = layers
        self.heads = heads
        self.ff = ff
        self.max_seq = max_seq
        self.causal_sdpa = causal_sdpa
        self.linear_attn_ratio = float(linear_attn_ratio)
        self.hybrid_layers = hybrid_layers
        self.linear_attn_impl = linear_attn_impl
        self.linear_attn_chunk_size = int(linear_attn_chunk_size)
        self.linear_attn_conv_kernel = int(linear_attn_conv_kernel)
        self.layer_types = layer_types
        self.tok = nn.Embedding(vocab, dim)
        self.pos = nn.Embedding(max_seq, dim)
        blocks = []
        replace_ffn = ttt_mode == "replace_ffn" and bool(selected)
        for idx, layer_type in enumerate(layer_types):
            if layer_type == "linear":
                blocks.append(GatedDeltaNetBlock(
                    dim, heads, ff, causal_sdpa=causal_sdpa,
                    linear_attn_impl=linear_attn_impl,
                    linear_attn_chunk_size=self.linear_attn_chunk_size,
                    linear_attn_conv_kernel=self.linear_attn_conv_kernel))
                continue
            layer_cfg = None
            if idx in selected:
                layer_cfg = dict(self.ttt_config)
                layer_cfg.pop("layers", None)
            blocks.append(Block(
                dim, heads, ff, causal_sdpa,
                ttt_config=layer_cfg,
                replace_ffn=replace_ffn and layer_cfg is not None))
        self.blocks = nn.ModuleList(blocks)
        self.ln = nn.LayerNorm(dim)
        self.head = nn.Linear(dim, vocab, bias=False)
        self.head.weight = self.tok.weight
        self.apply(self._init)
        for block in self.blocks:
            ttt = getattr(block, "ttt", None)
            if ttt is not None:
                ttt.reset_bias_()

    @classmethod
    def from_config(cls, config: dict) -> "TransformerLM":
        """Build a dense, hybrid or TTT model from a checkpoint config dict.

        Legacy dense configs (no ``ttt``/hybrid keys) produce the exact dense
        architecture; opt-in keys reconstruct TTT memory and/or Gated DeltaNet
        hybrid layers.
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
        return cls(
            int(config["vocab"]), int(config["dim"]), int(config["layers"]),
            int(config["heads"]), int(config["ff"]),
            max_seq=int(config.get("max_seq", 512)),
            causal_sdpa=bool(config.get("causal_sdpa", False)),
            linear_attn_ratio=float(config.get("linear_attn_ratio", 0.0)),
            hybrid_layers=hybrid_layers,
            linear_attn_impl=str(config.get("linear_attn_impl", "chunk")),
            linear_attn_chunk_size=int(config.get("linear_attn_chunk_size", 64)),
            linear_attn_conv_kernel=int(config.get("linear_attn_conv_kernel", 4)),
            **kwargs)

    def architecture_config(self) -> dict:
        """Config dict sufficient to rebuild this model and its state dict."""
        return {
            "vocab": self.vocab,
            "dim": self.dim,
            "layers": self.layers,
            "heads": self.heads,
            "ff": self.ff,
            "max_seq": self.max_seq,
            "causal_sdpa": self.causal_sdpa,
            "linear_attn_ratio": self.linear_attn_ratio,
            "hybrid_layers": self.hybrid_layers,
            "linear_attn_impl": self.linear_attn_impl,
            "linear_attn_chunk_size": self.linear_attn_chunk_size,
            "linear_attn_conv_kernel": self.linear_attn_conv_kernel,
            "layer_types": list(self.layer_types),
            "ttt": self.ttt_config,
        }

    @staticmethod
    def _init(module):
        if isinstance(module, nn.Linear):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if module.bias is not None:
                if not getattr(module, "_preserve_bias", False):
                    nn.init.zeros_(module.bias)
        elif isinstance(module, nn.Embedding):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)

    def forward(self, x):
        b, t = x.shape
        pos = torch.arange(t, device=x.device)
        h = self.tok(x) + self.pos(pos)[None, :, :]
        mask = None
        if not self.causal_sdpa:
            mask = torch.triu(
                torch.full((t, t), float("-inf"), device=x.device,
                           dtype=h.dtype), diagonal=1)
        for block in self.blocks:
            h = block(h, mask)
        return self.head(self.ln(h))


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
