"""Tests for opt-in modded-nanogpt style speedrun architectural tricks."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import torch
import torch.nn as nn

from atomzero.transformer import TransformerLM, transformer_from_config
from research.train_dense_lm import architecture_mismatch, forward_checkpointed

VOCAB = 64
DIM = 32
LAYERS = 4
HEADS = 4
FF = 64
SEQ = 16
BUCKETS = 37


# ---------------------------------------------------------------------------
# Frozen copy of the pre-change dense TransformerLM for default-off invariance.
# ---------------------------------------------------------------------------
class FrozenLegacyBlock(nn.Module):
    def __init__(self, dim: int, heads: int, ff: int,
                 causal_sdpa: bool = False):
        super().__init__()
        self.ln1 = nn.LayerNorm(dim)
        self.attn = nn.MultiheadAttention(dim, heads, batch_first=True)
        self.ln2 = nn.LayerNorm(dim)
        self.mlp = nn.Sequential(
            nn.Linear(dim, ff), nn.GELU(), nn.Linear(ff, dim))
        self.causal_sdpa = causal_sdpa
        self.heads = heads
        self.head_dim = dim // heads

    def _causal_attention(self, h):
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
        x = x + self.mlp(self.ln2(x))
        return x


class FrozenLegacyLM(nn.Module):
    def __init__(self, vocab: int, dim: int = 512, layers: int = 5,
                 heads: int = 8, ff: int = 2048, max_seq: int = 512,
                 causal_sdpa: bool = False):
        super().__init__()
        self.vocab = vocab
        self.max_seq = max_seq
        self.causal_sdpa = causal_sdpa
        self.tok = nn.Embedding(vocab, dim)
        self.pos = nn.Embedding(max_seq, dim)
        self.blocks = nn.ModuleList(
            [FrozenLegacyBlock(dim, heads, ff, causal_sdpa)
             for _ in range(layers)])
        self.ln = nn.LayerNorm(dim)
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


FEATURE_CASES = [
    pytest.param({"smear_gate": True}, id="smear"),
    pytest.param({"unet_skips": True}, id="unet"),
    pytest.param({"bigram_hash": True, "bigram_buckets": BUCKETS},
                 id="bigram"),
    pytest.param({"speedrun_tricks": True, "bigram_buckets": BUCKETS},
                 id="preset"),
]

ROUNDTRIP_CASES = [
    pytest.param({}, id="default"),
    *FEATURE_CASES,
]


def tiny_model(**kwargs) -> TransformerLM:
    torch.manual_seed(123)
    kwargs.setdefault("max_seq", SEQ)
    return TransformerLM(VOCAB, DIM, LAYERS, HEADS, FF, **kwargs)


def activate_tricks(model: TransformerLM) -> None:
    """Make zero-initialised trick parameters active for meaningful tests."""
    with torch.no_grad():
        if model.smear_gate is not None:
            model.smear_gate.copy_(
                torch.linspace(-0.4, 0.6, model.dim))
        if model.skip_weights is not None:
            model.skip_weights.fill_(0.05)


def param_count(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters())


# ---------------------------------------------------------------------------
# Default-off invariance
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("causal_sdpa", [False, True])
def test_default_off_matches_frozen_legacy(causal_sdpa: bool) -> None:
    torch.manual_seed(5)
    legacy = FrozenLegacyLM(VOCAB, DIM, 3, HEADS, FF, max_seq=SEQ,
                            causal_sdpa=causal_sdpa)
    model = TransformerLM(VOCAB, DIM, 3, HEADS, FF, max_seq=SEQ,
                          causal_sdpa=causal_sdpa)
    assert list(model.state_dict()) == list(legacy.state_dict())
    assert not model.uses_speedrun_tricks
    assert "smear_gate" not in model.state_dict()
    assert "skip_weights" not in model.state_dict()
    assert "bigram_embed.weight" not in model.state_dict()
    model.load_state_dict(legacy.state_dict())
    model.eval()
    legacy.eval()
    x = torch.randint(0, VOCAB, (2, SEQ))
    with torch.no_grad():
        expected = legacy(x)
        assert torch.equal(model(x), expected)
        assert torch.allclose(
            forward_checkpointed(model, x), expected,
            atol=1e-5, rtol=1e-4)


# ---------------------------------------------------------------------------
# Causality
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("causal_sdpa", [False, True])
@pytest.mark.parametrize("kwargs", FEATURE_CASES)
def test_speedrun_tricks_preserve_causality(kwargs: dict,
                                            causal_sdpa: bool) -> None:
    model = tiny_model(causal_sdpa=causal_sdpa, **kwargs)
    activate_tricks(model)
    model.eval()
    x = torch.randint(0, VOCAB, (2, SEQ))
    changed = x.clone()
    changed[:, 9:] = (changed[:, 9:] + 7) % VOCAB
    with torch.no_grad():
        full = model(x)
        changed_out = model(changed)
        prefix_out = model(x[:, :9])
    assert torch.allclose(full[:, :9], changed_out[:, :9],
                          atol=1e-5, rtol=1e-4)
    assert torch.allclose(full[:, :9], prefix_out, atol=1e-5, rtol=1e-4)


@pytest.mark.parametrize("causal_sdpa", [False, True])
@pytest.mark.parametrize("kwargs", FEATURE_CASES)
def test_checkpointed_forward_matches_direct(kwargs: dict,
                                             causal_sdpa: bool) -> None:
    model = tiny_model(causal_sdpa=causal_sdpa, **kwargs)
    activate_tricks(model)
    model.train()
    x = torch.randint(0, VOCAB, (2, SEQ))
    direct = model(x)
    ckpt_logits = forward_checkpointed(model, x)
    assert torch.allclose(direct, ckpt_logits, atol=1e-5, rtol=1e-4)
    loss = ckpt_logits.float().pow(2).mean()
    loss.backward()
    if model.smear_gate is not None:
        assert model.smear_gate.grad is not None
        assert float(model.smear_gate.grad.abs().sum()) > 0.0
    if model.skip_weights is not None:
        assert model.skip_weights.grad is not None
        assert float(model.skip_weights.grad.abs().sum()) > 0.0
    if model.bigram_embed is not None:
        grad = model.bigram_embed.weight.grad
        assert grad is not None and float(grad.abs().sum()) > 0.0
    first_block_grads = [p.grad for p in model.blocks[0].parameters()
                         if p.grad is not None]
    assert first_block_grads
    assert any(float(g.abs().sum()) > 0.0 for g in first_block_grads)


# ---------------------------------------------------------------------------
# SmearGate
# ---------------------------------------------------------------------------
def test_smear_gate_zero_init_is_identity() -> None:
    torch.manual_seed(9)
    base = TransformerLM(VOCAB, DIM, LAYERS, HEADS, FF, max_seq=SEQ)
    smear = TransformerLM(VOCAB, DIM, LAYERS, HEADS, FF, max_seq=SEQ,
                          smear_gate=True)
    assert torch.count_nonzero(smear.smear_gate).item() == 0
    result = smear.load_state_dict(base.state_dict(), strict=False)
    assert result.missing_keys == ["smear_gate"]
    assert result.unexpected_keys == []
    base.eval()
    smear.eval()
    x = torch.randint(0, VOCAB, (2, SEQ))
    with torch.no_grad():
        assert torch.equal(base(x), smear(x))


def test_smear_gate_formula_previous_token_only() -> None:
    model = tiny_model(smear_gate=True)
    activate_tricks(model)
    x = torch.randint(0, VOCAB, (2, SEQ))
    h = model.embed(x)
    t = x.shape[1]
    pos = model.pos(torch.arange(t))[None, :, :]
    tok = model.tok(x)
    prev = torch.cat(
        (torch.zeros_like(tok[:, :1]), tok[:, :-1]), dim=1)
    expected = tok + model.smear_gate * prev + pos
    assert torch.allclose(h, expected, atol=1e-6, rtol=1e-5)
    # Position 0 has a zero previous embedding: no shift mixing there.
    assert torch.allclose(
        h[:, 0], tok[:, 0] + model.pos(torch.tensor([0]))[None, :],
        atol=1e-6, rtol=1e-5)


def test_smear_gate_receives_gradient() -> None:
    model = tiny_model(smear_gate=True)
    x = torch.randint(0, VOCAB, (2, SEQ))
    loss = model(x).float().pow(2).mean()
    loss.backward()
    assert model.smear_gate.grad is not None
    assert float(model.smear_gate.grad.abs().sum()) > 0.0


# ---------------------------------------------------------------------------
# U-Net skips
# ---------------------------------------------------------------------------
def test_unet_skips_zero_init_matches_baseline() -> None:
    torch.manual_seed(9)
    base = TransformerLM(VOCAB, DIM, LAYERS, HEADS, FF, max_seq=SEQ)
    skip = TransformerLM(VOCAB, DIM, LAYERS, HEADS, FF, max_seq=SEQ,
                         unet_skips=True)
    assert skip.skip_weights.shape == (LAYERS // 2, DIM)
    assert torch.count_nonzero(skip.skip_weights).item() == 0
    result = skip.load_state_dict(base.state_dict(), strict=False)
    assert result.missing_keys == ["skip_weights"]
    assert result.unexpected_keys == []
    base.eval()
    skip.eval()
    x = torch.randint(0, VOCAB, (2, SEQ))
    with torch.no_grad():
        assert torch.equal(base(x), skip(x))
        skip.skip_weights.fill_(0.1)
        active = skip(x)
    assert not torch.allclose(base(x), active, atol=1e-5)


def test_unet_skips_receive_gradient() -> None:
    model = tiny_model(unet_skips=True)
    x = torch.randint(0, VOCAB, (2, SEQ))
    loss = model(x).float().pow(2).mean()
    loss.backward()
    assert model.skip_weights.grad is not None
    assert float(model.skip_weights.grad.abs().sum()) > 0.0


@pytest.mark.parametrize("layers", [1, 2, 3, 4, 5])
def test_unet_skip_pairs_for_layer_counts(layers: int) -> None:
    torch.manual_seed(3)
    model = TransformerLM(VOCAB, DIM, layers, HEADS, FF, max_seq=SEQ,
                          unet_skips=True)
    pairs = layers // 2
    if pairs:
        assert model.skip_weights.shape == (pairs, DIM)
        assert torch.count_nonzero(model.skip_weights).item() == 0
    else:
        assert model.skip_weights is None
    x = torch.randint(0, VOCAB, (2, SEQ))
    loss = model(x).float().pow(2).mean()
    loss.backward()
    if pairs:
        assert model.skip_weights.grad is not None
        assert float(model.skip_weights.grad.abs().sum()) > 0.0


# ---------------------------------------------------------------------------
# Bigram hash embedding
# ---------------------------------------------------------------------------
def test_bigram_hash_ids_are_causal_bounded_and_deterministic() -> None:
    model = tiny_model(bigram_hash=True, bigram_buckets=BUCKETS)
    x = torch.randint(0, VOCAB, (2, SEQ))
    ids = model.bigram_ids(x)
    assert ids.shape == x.shape
    assert int(ids.min()) >= 0 and int(ids.max()) < BUCKETS
    assert torch.equal(ids, model.bigram_ids(x))
    prev = torch.cat(
        (torch.full_like(x[:, :1], model.vocab), x[:, :-1]), dim=1)
    expected = (((prev * 1000003) ^ (x * 1000033)) % BUCKETS)
    assert torch.equal(ids, expected)
    # Position t only depends on x[t-1] and x[t], so future tokens cannot
    # change earlier bigram ids.
    changed = x.clone()
    changed[:, 10:] = (changed[:, 10:] + 5) % VOCAB
    changed_ids = model.bigram_ids(changed)
    assert torch.equal(ids[:, :10], changed_ids[:, :10])
    # Position 0 uses the sentinel and depends only on x[:, 0].
    assert torch.equal(ids[:, :1], changed_ids[:, :1])


def test_bigram_hash_gradient_and_embedding_use() -> None:
    model = tiny_model(bigram_hash=True, bigram_buckets=BUCKETS)
    x = torch.randint(0, VOCAB, (2, SEQ))
    loss = model(x).float().pow(2).mean()
    loss.backward()
    grad = model.bigram_embed.weight.grad
    assert grad is not None and float(grad.abs().sum()) > 0.0
    assert model.bigram_embed.weight.shape == (BUCKETS, DIM)
    assert "bigram_embed.weight" in model.state_dict()


def test_bigram_buckets_validation() -> None:
    with pytest.raises(ValueError):
        TransformerLM(VOCAB, DIM, 1, HEADS, FF, max_seq=SEQ,
                      bigram_hash=True, bigram_buckets=0)


# ---------------------------------------------------------------------------
# Checkpoint config roundtrip, loaders, mismatch guard
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("kwargs", ROUNDTRIP_CASES)
def test_checkpoint_config_roundtrip(tmp_path: Path, kwargs: dict) -> None:
    model = tiny_model(**kwargs)
    activate_tricks(model)
    model.eval()
    cfg = model.config_dict()
    json.dumps(cfg)  # config must be plain JSON-serializable values
    assert cfg["smear_gate"] == bool(model.smear_gate is not None)
    assert cfg["unet_skips"] == bool(model.use_unet_skips)
    assert cfg["bigram_hash"] == bool(model.use_bigram_hash)
    assert cfg["bigram_buckets"] == model.bigram_buckets
    payload = {"config": cfg, "state": model.state_dict(), "step": 1}
    torch.save(payload, tmp_path / "model.pt")
    loaded = torch.load(tmp_path / "model.pt", map_location="cpu",
                        weights_only=False)
    rebuilt = transformer_from_config(loaded["config"])
    assert list(rebuilt.state_dict()) == list(model.state_dict())
    rebuilt.load_state_dict(loaded["state"])
    rebuilt.eval()
    x = torch.randint(0, VOCAB, (2, SEQ))
    with torch.no_grad():
        assert torch.equal(model(x), rebuilt(x))


def test_transformer_from_config_legacy_defaults() -> None:
    cfg = {"vocab": VOCAB, "dim": DIM, "layers": LAYERS, "heads": HEADS,
           "ff": FF, "max_seq": SEQ}
    model = transformer_from_config(cfg)
    assert not model.uses_speedrun_tricks
    assert not model.causal_sdpa
    assert model.bigram_buckets == 2048
    assert set(model.state_dict()) == set(tiny_model().state_dict())


def test_eval_loaders_load_speedrun_checkpoint(tmp_path: Path) -> None:
    from research.eval_dense import build_model as eval_dense_build_model
    from research.eval_pretrain import load_model as eval_pretrain_load_model

    model = tiny_model(speedrun_tricks=True, bigram_buckets=BUCKETS,
                       causal_sdpa=True)
    activate_tricks(model)
    model.eval()
    payload = {"config": model.config_dict(),
               "state": model.state_dict(), "step": 1}
    torch.save(payload, tmp_path / "model.pt")
    x = torch.randint(0, VOCAB, (2, SEQ))
    with torch.no_grad():
        expected = model(x)
    loaded, cfg, ckpt = eval_pretrain_load_model(tmp_path)
    loaded.eval()
    assert cfg == model.config_dict()
    assert ckpt["step"] == 1
    with torch.no_grad():
        assert torch.allclose(expected, loaded(x), atol=1e-6, rtol=1e-5)
    dense_model, dense_cfg = eval_dense_build_model(payload)
    dense_model.eval()
    assert dense_cfg == model.config_dict()
    with torch.no_grad():
        assert torch.equal(expected, dense_model(x))


def test_architecture_mismatch_detects_flag_changes() -> None:
    base_cfg = tiny_model().config_dict()
    assert architecture_mismatch(base_cfg, base_cfg) == []
    assert architecture_mismatch({}, base_cfg) == []
    smear_cfg = tiny_model(smear_gate=True).config_dict()
    assert architecture_mismatch(smear_cfg, base_cfg) == ["smear_gate"]
    bigram_cfg = tiny_model(bigram_hash=True,
                            bigram_buckets=BUCKETS).config_dict()
    other = dict(bigram_cfg)
    other["bigram_buckets"] = BUCKETS + 1
    assert architecture_mismatch(bigram_cfg, other) == ["bigram_buckets"]
    off1 = {"bigram_hash": False, "bigram_buckets": 32}
    off2 = {"bigram_hash": False, "bigram_buckets": 64}
    assert architecture_mismatch(off1, off2) == []


# ---------------------------------------------------------------------------
# Parameter counts
# ---------------------------------------------------------------------------
def test_param_count_deltas_tiny() -> None:
    base = param_count(tiny_model())
    assert param_count(tiny_model(smear_gate=True)) - base == DIM
    assert (param_count(tiny_model(unet_skips=True)) - base
            == (LAYERS // 2) * DIM)
    assert (param_count(tiny_model(bigram_hash=True,
                                   bigram_buckets=BUCKETS)) - base
            == BUCKETS * DIM)
    assert (param_count(tiny_model(speedrun_tricks=True,
                                   bigram_buckets=BUCKETS)) - base
            == DIM + (LAYERS // 2) * DIM + BUCKETS * DIM)


@pytest.mark.parametrize("layers", [1, 2, 3, 4, 5])
def test_unet_param_count_delta_for_layer_counts(layers: int) -> None:
    torch.manual_seed(3)
    base = param_count(TransformerLM(VOCAB, DIM, layers, HEADS, FF,
                                     max_seq=SEQ))
    skipped = param_count(TransformerLM(VOCAB, DIM, layers, HEADS, FF,
                                        max_seq=SEQ, unet_skips=True))
    assert skipped - base == (layers // 2) * DIM


# ---------------------------------------------------------------------------
# CLI flags
# ---------------------------------------------------------------------------
def test_trainer_cli_accepts_speedrun_flags() -> None:
    root = Path(__file__).resolve().parents[1]
    env = dict(os.environ)
    env["PYTHONPATH"] = str(root / "src") + os.pathsep + env.get(
        "PYTHONPATH", "")
    result = subprocess.run(
        [sys.executable, str(root / "research" / "train_dense_lm.py"),
         "--help"],
        capture_output=True, text=True, cwd=root, env=env, timeout=120)
    assert result.returncode == 0, result.stderr
    for flag in ("--speedrun-tricks", "--smear-gate", "--unet-skips",
                 "--bigram-hash", "--bigram-buckets"):
        assert flag in result.stdout
