"""Focused tests for the combined modern-block + Gated DeltaNet hybrid stack.

The combo is opt-in (``modern_deltanet=True`` / ``--modern-deltanet``):
- defaults and the standalone modern/hybrid arms stay unchanged;
- modern norm/FFN upgrades apply to both layer types;
- full-attention-only modern features (RoPE, QK-norm, value residual, gated
  attention) apply only to full-attention layers and stay valid in the hybrid;
- checkpoint config/from_config/resume validation is fail-closed;
- the 63M configuration uses ``ff=1870`` (63,390,761 params, +0.0025%).
"""
from __future__ import annotations

import copy
import importlib.util
from pathlib import Path

import pytest
import torch
import torch.nn as nn

from atomzero.muon import MuonAdamW, build_optimizer
from atomzero.transformer import (
    Block,
    GatedDeltaNetBlock,
    RMSNorm,
    SwiGLU,
    TransformerLM,
    transformer_from_config,
)
from research.eval_dense import build_model as build_dense_model
from research.eval_pretrain import load_model as load_pretrain_model
from research.train_dense_lm import (
    architecture_mismatch,
    check_resume_architecture,
    check_resume_optimizer,
    forward_checkpointed,
)

ROOT = Path(__file__).resolve().parents[1]
DENSE_63M = 63_389_184
MATCHED_FF = 1870
MATCHED_63M = 63_390_761


def _load_trainer():
    spec = importlib.util.spec_from_file_location(
        "train_dense_lm_deltanet_under_test",
        ROOT / "research" / "train_dense_lm.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _tiny(*, seed: int = 0, **kwargs) -> TransformerLM:
    torch.manual_seed(seed)
    return TransformerLM(
        64, 32, 4, 4, 48, max_seq=32, **kwargs)


def test_parser_defaults_and_combo_flags() -> None:
    trainer = _load_trainer()
    parser = trainer.build_parser()

    default = parser.parse_args([])
    assert default.modern_deltanet is False
    assert default.arch == "transformer"
    assert default.modern_block is False
    assert default.linear_attn_ratio == 0.0
    assert default.optimizer == "adamw"

    combo = parser.parse_args(["--modern-deltanet"])
    assert combo.modern_deltanet is True
    assert combo.modern_block is False
    assert combo.linear_attn_ratio == 0.0
    assert combo.optimizer == "adamw"

    alias = parser.parse_args([
        "--arch", "modern-deltanet", "--optimizer", "muon"])
    assert alias.arch == "modern-deltanet"
    assert alias.optimizer == "muon"
    assert trainer.optimizer_metadata(alias)["optimizer_name"] == "muon"

    # Individual modern flags remain available alongside the hybrid flags.
    custom = parser.parse_args([
        "--modern-deltanet", "--hybrid-layers", "F,L,F,L",
        "--linear-attn-chunk-size", "8"])
    assert custom.modern_deltanet is True
    assert custom.hybrid_layers == "F,L,F,L"
    assert custom.linear_attn_chunk_size == 8


def test_preset_composition_and_defaults_preserved() -> None:
    model = _tiny(modern_deltanet=True, seed=1)
    assert model.modern_deltanet is True
    assert model.modern_block is True
    assert model.layer_types == [
        "linear", "linear", "linear", "full"]
    for flag in ("rope", "rmsnorm", "swiglu", "qk_norm",
                 "value_residual", "gated_attn"):
        assert getattr(model, flag) is True
    assert not hasattr(model, "pos")
    assert "pos.weight" not in model.state_dict()
    assert isinstance(model.ln, RMSNorm)

    linear_blocks = [b for b in model.blocks
                     if isinstance(b, GatedDeltaNetBlock)]
    full_blocks = [b for b in model.blocks if isinstance(b, Block)]
    assert len(linear_blocks) == 3 and len(full_blocks) == 1
    for block in linear_blocks:
        assert isinstance(block.ln1, RMSNorm)
        assert isinstance(block.ln2, RMSNorm)
        assert isinstance(block.mlp, SwiGLU)
        assert not hasattr(block, "q_norm")
        assert not hasattr(block, "k_norm")
        assert not hasattr(block, "attn_gate")
        assert not hasattr(block, "value_gate")
    full = full_blocks[0]
    assert isinstance(full.ln1, RMSNorm)
    assert isinstance(full.ln2, RMSNorm)
    assert isinstance(full.mlp, SwiGLU)
    assert isinstance(full.q_norm, RMSNorm)
    assert isinstance(full.k_norm, RMSNorm)
    assert isinstance(full.attn_gate, nn.Linear)
    # Only the first full-attention layer captures v; no gate yet.
    assert full.capture_value is True
    assert full.use_value_residual is False
    assert not hasattr(full, "value_gate")

    # Two full-attention layers: only the later one mixes the first value.
    two_full = _tiny(modern_deltanet=True, hybrid_layers="F,L,F,L", seed=2)
    assert two_full.layer_types == ["full", "linear", "full", "linear"]
    assert isinstance(two_full.blocks[1], GatedDeltaNetBlock)
    assert isinstance(two_full.blocks[1].ln1, RMSNorm)
    assert isinstance(two_full.blocks[1].mlp, SwiGLU)
    assert not hasattr(two_full.blocks[0], "value_gate")
    assert two_full.blocks[2].value_gate.shape == (1,)

    # Defaults stay unchanged: standalone hybrid still uses LayerNorm/GELU.
    default_hybrid = _tiny(linear_attn_ratio=0.75, seed=3)
    assert default_hybrid.modern_deltanet is False
    assert default_hybrid.modern_block is False
    assert default_hybrid.rope is False
    assert hasattr(default_hybrid, "pos")
    block = default_hybrid.blocks[0]
    assert isinstance(block, GatedDeltaNetBlock)
    assert isinstance(block.ln1, nn.LayerNorm)
    assert isinstance(block.mlp, nn.Sequential)
    assert not isinstance(block.mlp, SwiGLU)
    assert "blocks.0.q_norm.weight" not in default_hybrid.state_dict()


@pytest.mark.parametrize("impl", ["chunk", "recurrent"])
@pytest.mark.parametrize("causal_sdpa", [False, True])
def test_forward_backward_shapes_and_finite_grads(
        impl: str, causal_sdpa: bool) -> None:
    model = _tiny(
        modern_deltanet=True, linear_attn_impl=impl,
        causal_sdpa=causal_sdpa, hybrid_layers="L,L,F,F", seed=4)
    x = torch.randint(0, 64, (2, 13))
    logits = model(x)
    assert logits.shape == (2, 13, 64)
    assert torch.isfinite(logits).all()
    loss = logits.float().square().mean()
    loss.backward()
    nonzero_checked = 0
    for name, param in model.named_parameters():
        assert param.grad is not None, name
        assert torch.isfinite(param.grad).all(), name
        if name in (
                "blocks.0.attn.in_proj.weight",
                "blocks.0.mlp.gate_proj.weight",
                "blocks.0.ln1.weight",
                "blocks.3.attn_gate.weight",
                "blocks.3.value_gate",
                "ln.weight"):
            assert float(param.grad.abs().sum()) > 0.0, name
            nonzero_checked += 1
    assert nonzero_checked == 6


@pytest.mark.parametrize("impl", ["chunk", "recurrent"])
def test_modern_deltanet_causality(impl: str) -> None:
    model = _tiny(
        modern_deltanet=True, linear_attn_impl=impl, seed=5).eval()
    x = torch.randint(0, 64, (2, 17))
    changed = x.clone()
    changed[:, 10:] = (changed[:, 10:] + 7) % 64
    with torch.no_grad():
        a = model(x)
        b = model(changed)
    torch.testing.assert_close(
        a[:, :10], b[:, :10], atol=1e-5, rtol=1e-5)
    assert not torch.allclose(a[:, 10:], b[:, 10:])


@pytest.mark.parametrize("causal_sdpa", [False, True])
@pytest.mark.parametrize("kwargs", [
    {"modern_deltanet": True},
    {"linear_attn_ratio": 0.75},
    {"modern_deltanet": True, "hybrid_layers": "F,L,F,L"},
])
def test_checkpointed_forward_matches_direct(
        causal_sdpa: bool, kwargs: dict) -> None:
    torch.manual_seed(6)
    model = TransformerLM(
        64, 32, 4, 4, 64, max_seq=32,
        causal_sdpa=causal_sdpa, **kwargs)
    x = torch.randint(0, 64, (2, 11))
    direct = model(x)
    ckpt = forward_checkpointed(model, x)
    torch.testing.assert_close(ckpt, direct, atol=1e-6, rtol=1e-5)
    ckpt.float().square().mean().backward()
    for name, param in model.named_parameters():
        assert param.grad is not None, name
        assert torch.isfinite(param.grad).all(), name


def test_63m_capacity_matched_parameter_count() -> None:
    dense = TransformerLM(8192, 768, 8, 12, 3072, max_seq=512)
    assert sum(p.numel() for p in dense.parameters()) == DENSE_63M

    hybrid = TransformerLM(
        8192, 768, 8, 12, 3072, max_seq=512, linear_attn_ratio=0.75)
    assert sum(p.numel() for p in hybrid.parameters()) == 67_089_936

    matched = TransformerLM(
        8192, 768, 8, 12, MATCHED_FF, max_seq=512, modern_deltanet=True)
    params = sum(p.numel() for p in matched.parameters())
    assert matched.layer_types == [
        "linear", "linear", "linear", "full",
        "linear", "linear", "linear", "full"]
    assert params == MATCHED_63M
    # Nearest integer ff: one ff step changes 3 * dim * layers params, and
    # 1870 is closer than 1869/1871 (linearity in ff).
    step = 3 * 768 * 8
    assert abs(params - DENSE_63M) * 2 < step
    assert abs(params - step - DENSE_63M) > abs(params - DENSE_63M)
    assert abs(params + step - DENSE_63M) > abs(params - DENSE_63M)
    assert abs(params - DENSE_63M) / DENSE_63M < 0.0001
    # SwiGLU is applied to all 8 layers (linear + full).
    assert (params + step * (3072 - MATCHED_FF)) == 85_546_025


def test_config_roundtrip_and_eval_loaders(tmp_path) -> None:
    model = _tiny(
        modern_deltanet=True, causal_sdpa=True,
        linear_attn_chunk_size=8, seed=7).eval()
    cfg = model.config_dict()
    assert cfg["modern_deltanet"] is True
    assert cfg["modern_block"] is True
    assert cfg["layer_types"] == [
        "linear", "linear", "linear", "full"]
    assert cfg["linear_attn_ratio"] == 0.75
    assert cfg["hybrid_layers"] is None
    assert cfg["linear_attn_chunk_size"] == 8
    assert all(cfg[name] for name in (
        "rope", "rmsnorm", "swiglu", "qk_norm", "value_residual",
        "gated_attn"))

    restored = transformer_from_config(copy.deepcopy(cfg)).eval()
    restored.load_state_dict(model.state_dict())
    assert restored.config_dict() == cfg
    assert list(restored.state_dict()) == list(model.state_dict())
    x = torch.randint(0, 64, (2, 17))
    with torch.no_grad():
        expected = model(x)
        assert torch.equal(restored(x), expected)

    # Removing the derived preset key still rebuilds the same architecture
    # from the resolved flags + hybrid fields (backward-compatible configs).
    legacy_cfg = copy.deepcopy(cfg)
    legacy_cfg.pop("modern_deltanet")
    legacy = transformer_from_config(legacy_cfg).eval()
    legacy.load_state_dict(model.state_dict())
    assert legacy.config_dict() == dict(cfg, modern_deltanet=False)
    with torch.no_grad():
        assert torch.equal(legacy(x), expected)

    ckpt_dir = tmp_path / "modern_deltanet_ckpt"
    ckpt_dir.mkdir()
    payload = {"config": cfg, "state": model.state_dict(),
               "step": 21, "seen": 4300}
    torch.save(payload, ckpt_dir / "model.pt")
    loaded, loaded_cfg, loaded_ckpt = load_pretrain_model(ckpt_dir)
    loaded.eval()
    assert loaded_cfg == cfg
    assert loaded_ckpt["step"] == 21
    assert loaded.config_dict() == cfg
    with torch.no_grad():
        assert torch.equal(loaded(x), expected)
    dense_loaded, dense_cfg = build_dense_model(payload)
    dense_loaded.eval()
    assert dense_cfg == cfg
    with torch.no_grad():
        assert torch.equal(dense_loaded(x), expected)


def test_config_mismatch_and_resume_validation() -> None:
    trainer = _load_trainer()
    cfg = _tiny(modern_deltanet=True, seed=8).config_dict()
    assert trainer.architecture_mismatch(cfg, dict(cfg)) == []
    for key, value in (
            ("vocab", 128), ("dim", 64), ("layers", 3), ("heads", 8),
            ("ff", 64), ("max_seq", 16), ("causal_sdpa", True),
            ("rope", False), ("rmsnorm", False), ("swiglu", False),
            ("qk_norm", False), ("value_residual", False),
            ("gated_attn", False), ("logit_softcap", 5.0)):
        current = dict(cfg)
        current[key] = value
        assert key in trainer.architecture_mismatch(cfg, current), key

    model = _tiny(modern_deltanet=True, seed=8)
    saved_sig = trainer._hybrid_signature_from_checkpoint(cfg, 4)
    assert saved_sig == trainer._hybrid_signature(model)
    other = _tiny(modern_deltanet=True, hybrid_layers="F,L,F,L", seed=8)
    assert saved_sig != trainer._hybrid_signature(other)
    alternate = dict(cfg, hybrid_layers="F,L,F,L")
    assert (trainer._hybrid_signature_from_checkpoint(alternate, 4)
            != saved_sig)
    # Hybrid kernel config is part of the fail-closed signature.
    for key, value in (
            ("linear_attn_impl", "recurrent"),
            ("linear_attn_chunk_size", 16),
            ("linear_attn_conv_kernel", 2)):
        changed = dict(cfg)
        changed[key] = value
        assert (trainer._hybrid_signature_from_checkpoint(changed, 4)
                != saved_sig), key

    # architecture_mismatch itself now covers the hybrid schedule/kernel too.
    for key, value in (
            ("layer_types", ["full"] * 4),
            ("linear_attn_impl", "recurrent"),
            ("linear_attn_chunk_size", 16),
            ("linear_attn_conv_kernel", 2)):
        changed = dict(cfg)
        changed[key] = value
        assert key in trainer.architecture_mismatch(cfg, changed), key
        with pytest.raises(SystemExit):
            trainer.check_resume_architecture(cfg, changed)

    with pytest.raises(SystemExit) as exc:
        trainer.check_resume_architecture(
            dict(cfg, gated_attn=False), cfg)
    message = str(exc.value)
    assert "gated_attn" in message and "saved=False" in message
    trainer.check_resume_architecture(cfg, dict(cfg))
    # Legacy dense configs omitting hybrid keys stay compatible.
    legacy = {"vocab": 64, "dim": 32, "layers": 2, "heads": 4,
              "ff": 64, "max_seq": 16}
    assert trainer.architecture_mismatch(legacy, dict(legacy)) == []


def test_checkpoint_save_load_resume_roundtrip(tmp_path) -> None:
    trainer = _load_trainer()
    parser = trainer.build_parser()
    args = parser.parse_args([
        "--modern-deltanet", "--lr", "3e-4", "--warmup", "2"])
    assert args.optimizer == "adamw"

    torch.manual_seed(9)
    model = TransformerLM(
        64, 32, 4, 4, 48, max_seq=16, modern_deltanet=True,
        linear_attn_chunk_size=8)
    optimizer = build_optimizer(
        model, "adamw", lr=args.lr, betas=(0.9, 0.95), eps=1e-8,
        weight_decay=0.1)
    assert type(optimizer) is torch.optim.AdamW

    # Optimizer stays separately selectable (no Muon coupling in the model).
    muon_opt = build_optimizer(model, "muon", lr=3e-4)
    assert isinstance(muon_opt, MuonAdamW)
    assert sum(len(g["params"]) for g in muon_opt.param_groups) == len(
        list(model.parameters()))
    del muon_opt

    x = torch.randint(0, 64, (2, 16))
    y = torch.randint(0, 64, (2, 16))
    for _ in range(2):
        optimizer.zero_grad(set_to_none=True)
        logits = forward_checkpointed(model, x)
        loss = torch.nn.functional.cross_entropy(
            logits.reshape(-1, logits.size(-1)), y.reshape(-1))
        loss.backward()
        optimizer.step()
    next_batch = (torch.randint(0, 64, (2, 16)),
                  torch.randint(0, 64, (2, 16)))
    path = tmp_path / "model.pt"
    torch.save({
        "config": model.config_dict(),
        "state": model.state_dict(),
        "optimizer": optimizer.state_dict(),
        "optimizer_name": "adamw",
        "optimizer_config": trainer.checkpoint_optimizer_config(
            args, optimizer),
        "base_lr": args.lr,
        "warmup": args.warmup,
        "step": 2,
        "seen": 64,
    }, path)

    checkpoint = torch.load(path, map_location="cpu", weights_only=False)
    restored = transformer_from_config(checkpoint["config"])
    trainer.check_resume_architecture(
        checkpoint["config"], restored.config_dict())
    trainer.check_resume_optimizer(
        checkpoint, "adamw", args=args)
    restored.load_state_dict(checkpoint["state"])
    restored_opt = build_optimizer(
        restored, "adamw", lr=args.lr, betas=(0.9, 0.95), eps=1e-8,
        weight_decay=0.1)
    restored_opt.load_state_dict(checkpoint["optimizer"])

    # Wrong architecture flags/optimizer are rejected before weight loading.
    with pytest.raises(SystemExit):
        trainer.check_resume_architecture(
            dict(checkpoint["config"], rope=False),
            restored.config_dict())
    with pytest.raises(SystemExit):
        trainer.check_resume_optimizer(checkpoint, "muon", args=args)
    with pytest.raises(SystemExit):
        trainer.check_resume_optimizer(
            checkpoint, "adamw",
            args=parser.parse_args([
                "--modern-deltanet", "--lr", "6e-4", "--warmup", "2"]))

    # Continued training is identical from the saved vs restored state.
    for target, opt in ((model, optimizer), (restored, restored_opt)):
        opt.zero_grad(set_to_none=True)
        logits = forward_checkpointed(target, next_batch[0])
        loss = torch.nn.functional.cross_entropy(
            logits.reshape(-1, logits.size(-1)),
            next_batch[1].reshape(-1))
        loss.backward()
        opt.step()
    x_check = torch.randint(0, 64, (2, 16))
    model.eval()
    restored.eval()
    with torch.no_grad():
        torch.testing.assert_close(restored(x_check), model(x_check),
                                   atol=0, rtol=0)


def test_cpu_adamw_smoke_train_changes_modern_and_deltanet_params() -> None:
    torch.manual_seed(10)
    model = TransformerLM(
        64, 32, 4, 4, 48, max_seq=16, modern_deltanet=True,
        hybrid_layers="L,L,F,F", linear_attn_chunk_size=8)
    model.train()
    optimizer = build_optimizer(
        model, "adamw", lr=1e-2, betas=(0.9, 0.95), eps=1e-8,
        weight_decay=0.1)
    before = {name: param.detach().clone()
              for name, param in model.named_parameters()}
    tracked = (
        "blocks.0.attn.in_proj.weight",
        "blocks.0.mlp.gate_proj.weight",
        "blocks.0.ln1.weight",
        "blocks.3.mlp.up_proj.weight",
        "blocks.3.value_gate",
        "tok.weight",
        "ln.weight",
    )
    losses = []
    for step in range(4):
        x = torch.randint(0, 64, (2, 16))
        y = torch.randint(0, 64, (2, 16))
        optimizer.zero_grad(set_to_none=True)
        logits = forward_checkpointed(model, x)
        loss = torch.nn.functional.cross_entropy(
            logits.reshape(-1, logits.size(-1)), y.reshape(-1))
        loss.backward()
        optimizer.step()
        assert torch.isfinite(loss)
        losses.append(float(loss.detach()))
    assert len(losses) == 4 and all(torch.isfinite(torch.tensor(losses)))
    for name, param in model.named_parameters():
        assert torch.isfinite(param).all(), name
        if name in tracked:
            assert not torch.equal(before[name], param.detach()), name
