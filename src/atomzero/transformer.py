"""Small transformer LM and generation helpers for the chat product."""
from __future__ import annotations

import torch
import torch.nn as nn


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


class TransformerLM(nn.Module):
    def __init__(self, vocab: int, dim: int = 512, layers: int = 5,
                 heads: int = 8, ff: int = 2048, max_seq: int = 512,
                 causal_sdpa: bool = False,
                 ttt_layers: str | list[int] | tuple[int, ...] | None = None,
                 ttt_every: int = 0, ttt_mode: str = "residual",
                 ttt_chunk: int = 32, ttt_heads: int | None = None,
                 ttt_eps: float = 1e-6,
                 ttt_learnable_init: bool = True,
                 memory_module: str | None = None):
        super().__init__()
        if ttt_mode not in {"residual", "replace_ffn"}:
            raise ValueError(
                "ttt_mode must be 'residual' or 'replace_ffn'")
        if memory_module not in (None, "none", "ttt"):
            raise ValueError("memory_module must be None, 'none' or 'ttt'")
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

        self.vocab = vocab
        self.dim = dim
        self.layers = layers
        self.heads = heads
        self.ff = ff
        self.max_seq = max_seq
        self.causal_sdpa = causal_sdpa
        self.tok = nn.Embedding(vocab, dim)
        self.pos = nn.Embedding(max_seq, dim)
        blocks = []
        replace_ffn = ttt_mode == "replace_ffn" and bool(selected)
        for idx in range(layers):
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
            if block.ttt is not None:
                block.ttt.reset_bias_()

    @staticmethod
    def _init(module):
        if isinstance(module, nn.Linear):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if module.bias is not None:
                if not getattr(module, "_preserve_bias", False):
                    nn.init.zeros_(module.bias)
        elif isinstance(module, nn.Embedding):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)

    @classmethod
    def from_config(cls, config: dict) -> "TransformerLM":
        """Build a model from a checkpoint ``config`` dict.

        Dense checkpoints (without a ``ttt`` entry) produce the exact dense
        architecture; TTT checkpoints reconstruct the opt-in memory layers.
        """
        ttt = config.get("ttt") or {}
        kwargs = {}
        if ttt and ttt.get("enabled", True):
            kwargs.update(
                ttt_layers=list(ttt.get("layers", [])),
                ttt_mode=ttt.get("mode", "residual"),
                ttt_chunk=int(ttt.get("chunk", 32)),
                ttt_heads=ttt.get("heads"),
                ttt_eps=float(ttt.get("eps", 1e-6)),
                ttt_learnable_init=bool(ttt.get("learnable_init", True)),
            )
        return cls(
            int(config["vocab"]), int(config["dim"]), int(config["layers"]),
            int(config["heads"]), int(config["ff"]),
            max_seq=int(config.get("max_seq", 512)),
            causal_sdpa=bool(config.get("causal_sdpa", False)),
            **kwargs)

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
