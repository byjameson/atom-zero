"""Tests for the opt-in modern transformer block upgrades."""
from __future__ import annotations

import json
import math
import sys

import numpy as np
import pytest
import torch
import torch.nn as nn

from atomzero.transformer import (
    RMSNorm, SwiGLU, TransformerLM, _apply_rope, _rope_tables,
    transformer_from_config)
from atomzero.transformer import generate
from research.eval_dense import build_model as build_dense_model
from research.eval_pretrain import load_model as load_pretrain_model
from research.train_dense_lm import (
    architecture_mismatch, forward_checkpointed)

FEATURES = ("rope", "rmsnorm", "swiglu", "qk_norm", "value_residual",
            "gated_attn")
FEATURE_CASES = [
    {"rope": True},
    {"rmsnorm": True},
    {"swiglu": True},
    {"qk_norm": True},
    {"value_residual": True},
    {"gated_attn": True},
    {"logit_softcap": 5.0},
    {"modern_block": True},
    {"modern_block": True, "causal_sdpa": True},
]


class _LegacyBlock(nn.Module):
    """Frozen copy of the pre-modern Block for equivalence checks."""

    def __init__(self, dim, heads, ff):
        super().__init__()
        self.ln1 = nn.LayerNorm(dim)
        self.attn = nn.MultiheadAttention(dim, heads, batch_first=True)
        self.ln2 = nn.LayerNorm(dim)
        self.mlp = nn.Sequential(
            nn.Linear(dim, ff), nn.GELU(), nn.Linear(ff, dim))

    def forward(self, x, mask=None):
        h = self.ln1(x)
        a, _ = self.attn(h, h, h, attn_mask=mask, need_weights=False)
        x = x + a
        x = x + self.mlp(self.ln2(x))
        return x


class _LegacyLM(nn.Module):
    def __init__(self, vocab, dim, layers, heads, ff, max_seq):
        super().__init__()
        self.tok = nn.Embedding(vocab, dim)
        self.pos = nn.Embedding(max_seq, dim)
        self.blocks = nn.ModuleList(
            [_LegacyBlock(dim, heads, ff) for _ in range(layers)])
        self.ln = nn.LayerNorm(dim)
        self.head = nn.Linear(dim, vocab, bias=False)
        self.head.weight = self.tok.weight

    def forward(self, x):
        b, t = x.shape
        pos = torch.arange(t, device=x.device)
        h = self.tok(x) + self.pos(pos)[None, :, :]
        mask = torch.triu(
            torch.full((t, t), float("-inf"), device=x.device,
                       dtype=h.dtype), diagonal=1)
        for block in self.blocks:
            h = block(h, mask)
        return self.head(self.ln(h))


def _tiny(**kwargs) -> TransformerLM:
    torch.manual_seed(0)
    return TransformerLM(
        64, 32, 3, 4, 48, max_seq=16, **kwargs).eval()


class _TinyTokenizer:
    def encode(self, prompt):
        return type("Enc", (), {"ids": [3, 4, 5]})()

    def token_to_id(self, name):
        return {"<|user|>": 0, "<|end|>": 1, "<|assistant|>": 2}[name]

    def decode(self, ids, skip_special_tokens=False):
        return " ".join(str(i) for i in ids)


def test_default_keys_and_logits_match_legacy_reference():
    torch.manual_seed(3)
    default = TransformerLM(
        64, 32, 2, 4, 64, max_seq=16).eval()
    legacy = _LegacyLM(64, 32, 2, 4, 64, 16).eval()
    legacy.load_state_dict(default.state_dict(), strict=True)
    assert list(default.state_dict()) == list(legacy.state_dict())
    cfg = default.config_dict()
    for name in FEATURES:
        assert cfg[name] is False
    assert cfg["modern_block"] is False
    assert cfg["logit_softcap"] == 0.0
    assert default.uses_modern_block is False
    x = torch.randint(0, 64, (2, 16))
    with torch.no_grad():
        expected = legacy(x)
        actual = default(x)
    assert torch.allclose(expected, actual, atol=1e-6, rtol=1e-5)


def test_default_state_dict_key_set_is_preserved():
    model = TransformerLM(64, 32, 1, 4, 64, max_seq=16)
    expected = {
        "tok.weight", "pos.weight",
        "blocks.0.ln1.weight", "blocks.0.ln1.bias",
        "blocks.0.attn.in_proj_weight", "blocks.0.attn.in_proj_bias",
        "blocks.0.attn.out_proj.weight", "blocks.0.attn.out_proj.bias",
        "blocks.0.ln2.weight", "blocks.0.ln2.bias",
        "blocks.0.mlp.0.weight", "blocks.0.mlp.0.bias",
        "blocks.0.mlp.2.weight", "blocks.0.mlp.2.bias",
        "ln.weight", "ln.bias", "head.weight",
    }
    assert set(model.state_dict()) == expected


@pytest.mark.parametrize("kwargs", FEATURE_CASES)
def test_causality_for_every_component_and_preset(kwargs):
    model = _tiny(**kwargs)
    x = torch.randint(0, 64, (2, 8))
    changed = x.clone()
    changed[:, 5] = (changed[:, 5] + 7) % 64
    with torch.no_grad():
        a = model(x)
        b = model(changed)
    assert torch.allclose(a[:, :5], b[:, :5], atol=1e-6, rtol=1e-5)
    assert not torch.allclose(a[:, 5:], b[:, 5:], atol=1e-7, rtol=1e-6)


def test_rope_removes_position_table_and_rotates_relatively():
    model = _tiny(rope=True)
    assert not hasattr(model, "pos")
    assert "pos.weight" not in model.state_dict()

    torch.manual_seed(5)
    q = torch.randn(1, 2, 4, 8)
    k = torch.randn(1, 2, 4, 8)
    cos, sin = _rope_tables(5, 8, q.device, q.dtype)
    q_rot = _apply_rope(q, cos[:, :, :4], sin[:, :, :4])
    k_rot = _apply_rope(k, cos[:, :, :4], sin[:, :, :4])
    q_shift = _apply_rope(q, cos[:, :, 1:5], sin[:, :, 1:5])
    k_shift = _apply_rope(k, cos[:, :, 1:5], sin[:, :, 1:5])
    dots = (q_rot * k_rot).sum(-1)
    dots_shift = (q_shift * k_shift).sum(-1)
    assert torch.allclose(dots, dots_shift, atol=1e-5, rtol=1e-5)
    assert torch.allclose(q_rot.norm(dim=-1), q.norm(dim=-1),
                          atol=1e-5, rtol=1e-5)
    assert not torch.allclose(q_rot, q, atol=1e-4)
    with pytest.raises(ValueError, match="even head_dim"):
        TransformerLM(64, 36, 2, 4, 48, max_seq=16, rope=True)


def test_component_modules_and_parameter_shapes():
    rms = _tiny(rmsnorm=True)
    assert isinstance(rms.ln, RMSNorm)
    assert isinstance(rms.blocks[0].ln1, RMSNorm)
    assert isinstance(rms.blocks[0].ln2, RMSNorm)
    assert "ln.bias" not in rms.state_dict()

    swi = _tiny(swiglu=True)
    assert isinstance(swi.blocks[0].mlp, SwiGLU)
    for key in ("gate_proj.weight", "up_proj.weight", "down_proj.weight"):
        assert f"blocks.0.mlp.{key}" in swi.state_dict()

    qkn = _tiny(qk_norm=True)
    assert isinstance(qkn.blocks[0].q_norm, RMSNorm)
    assert isinstance(qkn.blocks[0].k_norm, RMSNorm)
    assert qkn.blocks[0].q_norm.weight.shape == (8,)
    assert qkn.blocks[0].k_norm.weight.shape == (8,)

    gated = _tiny(gated_attn=True)
    assert isinstance(gated.blocks[0].attn_gate, nn.Linear)
    assert gated.blocks[0].attn_gate.out_features == 4

    vr = _tiny(value_residual=True)
    assert not hasattr(vr.blocks[0], "value_gate")
    for block in vr.blocks[1:]:
        assert block.value_gate.shape == (1,)
        assert torch.equal(block.value_gate, torch.zeros(1))


def test_value_residual_gate_is_zero_init_and_changes_output():
    model = _tiny(value_residual=True)
    x = torch.randint(0, 64, (2, 6))
    with torch.no_grad():
        before = model(x)
    with torch.no_grad():
        for block in model.blocks[1:]:
            block.value_gate.fill_(1.0)
        after = model(x)
    assert not torch.allclose(before, after, atol=1e-5)
    model.zero_grad(set_to_none=True)
    loss = model(x).float().square().mean()
    loss.backward()
    for block in model.blocks[1:]:
        grad = block.value_gate.grad
        assert grad is not None and torch.isfinite(grad).all()
        assert grad.abs().sum() > 0


def test_logit_softcap_matches_formula_and_bounds_logits():
    torch.manual_seed(11)
    base = TransformerLM(64, 32, 2, 4, 64, max_seq=16).eval()
    capped = TransformerLM(
        64, 32, 2, 4, 64, max_seq=16, logit_softcap=7.0).eval()
    capped.load_state_dict(base.state_dict())
    x = torch.randint(0, 64, (2, 10))
    with torch.no_grad():
        raw = base(x)
        got = capped(x)
    expected = 7.0 * torch.tanh(raw / 7.0)
    assert torch.allclose(got, expected, atol=1e-5, rtol=1e-5)
    assert float(got.abs().max()) <= 7.0
    with pytest.raises(ValueError, match="logit_softcap"):
        TransformerLM(64, 32, 1, 4, 64, max_seq=16, logit_softcap=-1.0)


@pytest.mark.parametrize("kwargs", FEATURE_CASES)
def test_backward_has_finite_gradients_for_all_parameters(kwargs):
    model = _tiny(**kwargs)
    model.train()
    x = torch.randint(0, 64, (2, 8))
    logits = model(x)
    loss = logits.float().square().mean()
    loss.backward()
    for name, param in model.named_parameters():
        assert param.grad is not None, name
        assert torch.isfinite(param.grad).all(), name
    if kwargs.get("value_residual") or kwargs.get("modern_block"):
        for block in model.blocks[1:]:
            assert block.value_gate.grad is not None
            assert block.value_gate.grad.abs().sum() > 0


def test_checkpointed_forward_matches_direct_and_backprops():
    for kwargs in ({"modern_block": True},
                   {"modern_block": True, "causal_sdpa": True},
                   {"value_residual": True, "rope": True},
                   {"logit_softcap": 10.0}):
        torch.manual_seed(13)
        model = TransformerLM(
            64, 32, 3, 4, 48, max_seq=16, **kwargs)
        x = torch.randint(0, 64, (2, 8))
        direct = model(x)
        ckpt = forward_checkpointed(model, x)
        assert torch.allclose(direct, ckpt, atol=1e-6, rtol=1e-5)
        ckpt.float().square().mean().backward()
        for name, param in model.named_parameters():
            assert param.grad is not None, name
            assert torch.isfinite(param.grad).all(), name


def test_generation_works_with_modern_block():
    model = _tiny(modern_block=True, logit_softcap=15.0)
    text, stop = generate(
        model, _TinyTokenizer(), "hello", max_new=4, temperature=1e-5,
        top_k=1, repetition_penalty=1.0)
    assert isinstance(text, str)
    assert stop in ("max", "end", "tag")


@pytest.mark.parametrize("extra", [
    {}, {"rope": True}, {"rmsnorm": True}, {"swiglu": True},
    {"qk_norm": True}, {"value_residual": True}, {"gated_attn": True},
    {"logit_softcap": 15.0}, {"modern_block": True}])
def test_checkpoint_config_roundtrip(tmp_path, extra):
    model = _tiny(**extra)
    config = model.config_dict()
    path = tmp_path / "model.pt"
    torch.save({"config": config, "state": model.state_dict(),
                "step": 12, "seen": 3456}, path)
    ckpt = torch.load(path, map_location="cpu", weights_only=False)
    restored = transformer_from_config(ckpt["config"])
    restored.load_state_dict(ckpt["state"])
    assert restored.config_dict() == config
    x = torch.randint(0, 64, (2, 8))
    with torch.no_grad():
        assert torch.allclose(model(x), restored(x), atol=1e-6)
    pred_model, pred_config, pred_ckpt = load_pretrain_model(
        tmp_path)
    assert isinstance(pred_model, TransformerLM)
    assert pred_config["rope"] == config["rope"]
    assert pred_config["logit_softcap"] == config["logit_softcap"]
    assert pred_ckpt["step"] == 12
    with torch.no_grad():
        assert torch.allclose(model(x), pred_model(x), atol=1e-6)
    dense_model, dense_cfg = build_dense_model(ckpt)
    assert dense_cfg["max_seq"] == 16
    with torch.no_grad():
        assert torch.allclose(model(x), dense_model(x), atol=1e-6)
        assert torch.allclose(
            model(x), forward_checkpointed(dense_model, x), atol=1e-6)


def test_legacy_config_without_new_fields_loads_as_default():
    legacy_cfg = {"vocab": 64, "dim": 32, "layers": 2, "heads": 4,
                  "ff": 64, "max_seq": 16}
    torch.manual_seed(17)
    baseline = TransformerLM(64, 32, 2, 4, 64, max_seq=16).eval()
    model = transformer_from_config(legacy_cfg).eval()
    model.load_state_dict(baseline.state_dict())
    assert list(model.state_dict()) == list(baseline.state_dict())
    x = torch.randint(0, 64, (2, 16))
    with torch.no_grad():
        assert torch.allclose(model(x), baseline(x), atol=1e-6)


def test_architecture_mismatch_detects_flag_differences():
    default = {"rope": False, "rmsnorm": False, "swiglu": False,
               "qk_norm": False, "value_residual": False,
               "gated_attn": False, "logit_softcap": 0.0}
    assert architecture_mismatch({}, default) == []
    assert architecture_mismatch({"rope": True}, default) == ["rope"]
    assert architecture_mismatch(
        {"logit_softcap": 15.0}, default) == ["logit_softcap"]
    assert architecture_mismatch(default, default) == []


def test_eval_dense_cli_runs_on_modern_checkpoint(tmp_path, monkeypatch,
                                                  capsys):
    from research import eval_dense
    seq = 4
    tokens = (np.arange(400, dtype=np.uint16) % 8).astype(np.uint16)
    tokens.tofile(tmp_path / "tokens.bin")
    torch.manual_seed(19)
    model = TransformerLM(
        8, 16, 2, 2, 32, max_seq=seq, modern_block=True)
    ckpt_dir = tmp_path / "ckpt"
    ckpt_dir.mkdir()
    torch.save({"config": model.config_dict(), "state": model.state_dict(),
                "step": 5, "seen": 500}, ckpt_dir / "model.pt")
    monkeypatch.setattr(eval_dense, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", [
        "eval_dense.py", "--checkpoint", "ckpt/model.pt",
        "--corpus", "tokens.bin", "--chunks", "2"])
    assert eval_dense.main() == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["chunks"] == 2
    assert math.isfinite(payload["val_loss"])
    assert math.isfinite(payload["perplexity"])


def test_63m_parameter_counts():
    dense = TransformerLM(8192, 768, 8, 12, 3072, max_seq=512)
    dense_params = sum(p.numel() for p in dense.parameters())
    assert dense_params == 63_389_184
    modern = TransformerLM(
        8192, 768, 8, 12, 3072, max_seq=512, modern_block=True)
    modern_params = sum(p.numel() for p in modern.parameters())
    assert modern_params == 81_901_415
    matched = TransformerLM(
        8192, 768, 8, 12, 2048, max_seq=512, modern_block=True)
    matched_params = sum(p.numel() for p in matched.parameters())
    assert matched_params == 63_027_047
    assert abs(matched_params - dense_params) / dense_params < 0.01
