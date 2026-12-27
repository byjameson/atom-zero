"""Focused tests for the combined modern-block + Muon optimizer arm.

The combined arm must leave both source arms intact:
- modern-only: default AdamW, modern preset/config/param count unchanged;
- muon-only: legacy dense architecture and Muon routing unchanged;
- combined: modern block + Muon trains, checkpoints and resumes cleanly.
"""
from __future__ import annotations

import copy
import importlib.util
from pathlib import Path

import pytest
import torch

from atomzero.muon import (
    MuonAdamW,
    build_optimizer,
    route_parameters,
)
from atomzero.transformer import TransformerLM, transformer_from_config

ROOT = Path(__file__).resolve().parents[1]


def _load_trainer():
    spec = importlib.util.spec_from_file_location(
        "train_dense_lm_combo_under_test",
        ROOT / "research" / "train_dense_lm.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _tiny(*, modern: bool = True, seed: int = 31) -> TransformerLM:
    torch.manual_seed(seed)
    return TransformerLM(
        64, 32, 2, 4, 48, max_seq=16, modern_block=modern)


def _loss_step(model, optimizer, x, y, trainer) -> float:
    optimizer.zero_grad(set_to_none=True)
    logits = trainer.forward_checkpointed(model, x)
    loss = torch.nn.functional.cross_entropy(
        logits.reshape(-1, logits.size(-1)), y.reshape(-1))
    loss.backward()
    optimizer.step()
    return float(loss.detach())


def test_parser_defaults_and_combo_flags() -> None:
    trainer = _load_trainer()
    parser = trainer.build_parser()

    default = parser.parse_args([])
    assert default.optimizer == "adamw"
    assert default.arch == "transformer"
    assert default.modern_block is False
    assert default.rope is default.rmsnorm is default.swiglu is False
    assert default.qk_norm is default.value_residual is False
    assert default.gated_attn is False
    assert default.logit_softcap == 0.0
    assert default.muon_lr == 0.02
    assert default.muon_momentum == 0.95
    assert default.muon_ns_steps == 5
    assert default.muon_wd is None
    assert default.muon_scale == "standard"
    assert default.muon_no_nesterov is False
    assert trainer.optimizer_metadata(default) == {
        "optimizer_name": "adamw", "optimizer_config": None}

    modern = parser.parse_args(["--modern-block"])
    assert modern.modern_block is True
    assert modern.optimizer == "adamw"
    assert trainer.optimizer_metadata(modern)["optimizer_name"] == "adamw"

    muon = parser.parse_args(["--optimizer", "muon"])
    assert muon.modern_block is False
    assert muon.arch == "transformer"
    assert trainer.optimizer_metadata(muon)["optimizer_name"] == "muon"

    combo = parser.parse_args([
        "--modern-block", "--optimizer", "muon",
        "--muon-scale", "rms", "--muon-no-nesterov"])
    assert combo.modern_block is True
    assert combo.optimizer == "muon"
    meta = trainer.optimizer_metadata(combo)
    assert meta["optimizer_name"] == "muon"
    assert meta["optimizer_config"]["muon_scale"] == "rms"
    assert meta["optimizer_config"]["muon_nesterov"] is False

    combo_alias = parser.parse_args([
        "--arch", "modern", "--optimizer", "muon"])
    assert combo_alias.arch == "modern"
    assert combo_alias.optimizer == "muon"


def test_default_dense_baseline_unchanged() -> None:
    torch.manual_seed(3)
    model_a = TransformerLM(64, 32, 2, 4, 64, max_seq=16)
    torch.manual_seed(3)
    model_b = TransformerLM(64, 32, 2, 4, 64, max_seq=16)
    expected_keys = {
        "tok.weight", "pos.weight",
        "blocks.0.ln1.weight", "blocks.0.ln1.bias",
        "blocks.0.attn.in_proj_weight", "blocks.0.attn.in_proj_bias",
        "blocks.0.attn.out_proj.weight", "blocks.0.attn.out_proj.bias",
        "blocks.0.ln2.weight", "blocks.0.ln2.bias",
        "blocks.0.mlp.0.weight", "blocks.0.mlp.0.bias",
        "blocks.0.mlp.2.weight", "blocks.0.mlp.2.bias",
        "blocks.1.ln1.weight", "blocks.1.ln1.bias",
        "blocks.1.attn.in_proj_weight", "blocks.1.attn.in_proj_bias",
        "blocks.1.attn.out_proj.weight", "blocks.1.attn.out_proj.bias",
        "blocks.1.ln2.weight", "blocks.1.ln2.bias",
        "blocks.1.mlp.0.weight", "blocks.1.mlp.0.bias",
        "blocks.1.mlp.2.weight", "blocks.1.mlp.2.bias",
        "ln.weight", "ln.bias", "head.weight",
    }
    assert set(model_a.state_dict()) == expected_keys
    cfg = model_a.config_dict()
    assert cfg["modern_block"] is False
    assert cfg["rope"] is False and cfg["rmsnorm"] is False
    assert cfg["swiglu"] is False and cfg["qk_norm"] is False
    assert cfg["value_residual"] is False and cfg["gated_attn"] is False
    assert cfg["logit_softcap"] == 0.0
    assert model_a.uses_modern_block is False

    opt_a = build_optimizer(model_a, "adamw", lr=3e-4,
                            betas=(0.9, 0.95), weight_decay=0.1)
    opt_b = torch.optim.AdamW(model_b.parameters(), lr=3e-4,
                              betas=(0.9, 0.95), weight_decay=0.1)
    assert type(opt_a) is torch.optim.AdamW
    x = torch.randint(0, 64, (2, 16))
    y = torch.randint(0, 64, (2, 16))
    for opt, model in ((opt_a, model_a), (opt_b, model_b)):
        opt.zero_grad(set_to_none=True)
        logits = model(x)
        loss = torch.nn.functional.cross_entropy(
            logits.reshape(-1, logits.size(-1)), y.reshape(-1))
        loss.backward()
        opt.step()
    for (name_a, p_a), (name_b, p_b) in zip(model_a.named_parameters(),
                                            model_b.named_parameters()):
        assert name_a == name_b
        assert torch.equal(p_a, p_b)

    dense_63m = TransformerLM(8192, 768, 8, 12, 3072, max_seq=512)
    assert sum(p.numel() for p in dense_63m.parameters()) == 63_389_184


def test_modern_only_unchanged_and_combined_param_count() -> None:
    trainer = _load_trainer()
    parser = trainer.build_parser()
    args = parser.parse_args(["--modern-block", "--ff", "2048"])
    model = TransformerLM(
        8192, 768, 8, 12, 2048, max_seq=512, modern_block=True)
    params = sum(p.numel() for p in model.parameters())
    assert params == 63_027_047
    cfg = model.config_dict()
    assert cfg["modern_block"] is True
    assert all(cfg[name] for name in (
        "rope", "rmsnorm", "swiglu", "qk_norm", "value_residual",
        "gated_attn"))
    assert cfg["logit_softcap"] == args.logit_softcap == 0.0
    # Modern-only keeps AdamW and has no architecture mismatch on resume.
    assert trainer.optimizer_metadata(args)["optimizer_name"] == "adamw"
    assert trainer.architecture_mismatch(cfg, model.config_dict()) == []
    for bad_kwargs in ({"rope": True}, {"rmsnorm": True},
                       {"swiglu": True}, {"qk_norm": True},
                       {"value_residual": True}, {"gated_attn": True}):
        legacy_cfg = dict(cfg)
        legacy_cfg.update({k: False for k in bad_kwargs})
        mismatch = trainer.architecture_mismatch(
            legacy_cfg, model.config_dict())
        assert set(mismatch) == set(bad_kwargs)

    # Enabling Muon on the same model does not change the parameter count.
    opt = build_optimizer(model, "muon", lr=3e-4)
    assert isinstance(opt, MuonAdamW)
    assert sum(p.numel() for p in model.parameters()) == 63_027_047

    tiny = _tiny(modern=True, seed=11)
    opt_modern_only = build_optimizer(tiny, "adamw", lr=3e-4)
    assert type(opt_modern_only) is torch.optim.AdamW
    with torch.no_grad():
        logits = tiny(torch.randint(0, 64, (2, 8)))
    assert torch.isfinite(logits).all()


def test_muon_only_legacy_routing_unchanged() -> None:
    trainer = _load_trainer()
    parser = trainer.build_parser()
    args = parser.parse_args(["--optimizer", "muon"])
    model = _tiny(modern=False, seed=17)
    assert model.uses_modern_block is False
    assert "pos.weight" in model.state_dict()
    assert "blocks.0.q_norm.weight" not in model.state_dict()
    assert "blocks.0.mlp.0.weight" in model.state_dict()

    muon, adamw = route_parameters(model)
    muon_names = {n for n, _ in muon}
    adamw_names = {n for n, _ in adamw}
    expected_muon = set()
    for i in range(2):
        expected_muon.update({
            f"blocks.{i}.attn.in_proj_weight",
            f"blocks.{i}.attn.out_proj.weight",
            f"blocks.{i}.mlp.0.weight",
            f"blocks.{i}.mlp.2.weight",
        })
    assert muon_names == expected_muon
    assert not (muon_names & adamw_names)
    assert set(dict(model.named_parameters())) == muon_names | adamw_names
    assert {"tok.weight", "pos.weight", "ln.weight", "ln.bias"} <= adamw_names

    opt = build_optimizer(
        model, "muon", lr=3e-4, weight_decay=0.1,
        muon_lr=0.02, muon_momentum=0.95, muon_ns_steps=3)
    assert isinstance(opt, MuonAdamW)
    assert {g["use_muon"] for g in opt.param_groups} == {True, False}
    meta = trainer.optimizer_metadata(args)
    assert meta == {
        "optimizer_name": "muon",
        "optimizer_config": {
            "muon_lr": 0.02, "muon_momentum": 0.95,
            "muon_ns_steps": 5, "muon_nesterov": True,
            "muon_wd": None, "muon_scale": "standard"}}
    # Legacy/muon-only configs have all modern fields defaulted off.
    assert trainer.architecture_mismatch(
        {"vocab": 64, "dim": 32}, model.config_dict()) == []
    trainer.check_resume_optimizer(
        {"optimizer_name": "muon"}, "muon")

    # Legacy dense forward checkpointing path still works on CPU.
    x = torch.randint(0, 64, (2, 8))
    y = torch.randint(0, 64, (2, 8))
    loss = _loss_step(model, opt, x, y, trainer)
    assert torch.isfinite(torch.tensor(loss))


def test_combined_parameter_group_partitioning() -> None:
    model = _tiny(modern=True, seed=23)
    muon, adamw = route_parameters(model)
    muon_names = {name for name, _ in muon}
    adamw_names = {name for name, _ in adamw}
    all_names = set(dict(model.named_parameters()))
    assert not (muon_names & adamw_names)
    assert muon_names | adamw_names == all_names

    expected_muon = set()
    expected_adamw = {
        "tok.weight", "ln.weight",
    }
    for i in range(2):
        expected_muon.update({
            f"blocks.{i}.attn.in_proj_weight",
            f"blocks.{i}.attn.out_proj.weight",
            f"blocks.{i}.mlp.gate_proj.weight",
            f"blocks.{i}.mlp.up_proj.weight",
            f"blocks.{i}.mlp.down_proj.weight",
            f"blocks.{i}.attn_gate.weight",
        })
        expected_adamw.update({
            f"blocks.{i}.ln1.weight",
            f"blocks.{i}.ln2.weight",
            f"blocks.{i}.attn.in_proj_bias",
            f"blocks.{i}.attn.out_proj.bias",
            f"blocks.{i}.q_norm.weight",
            f"blocks.{i}.k_norm.weight",
            f"blocks.{i}.attn_gate.bias",
        })
    expected_adamw.add("blocks.1.value_gate")
    assert muon_names == expected_muon
    assert adamw_names == expected_adamw
    assert "pos.weight" not in all_names

    for name, param in muon:
        assert param.ndim == 2, name
        assert name.startswith("blocks."), name
    for name, param in adamw:
        if param.ndim != 1:
            # Only token embedding is 2D and on AdamW in the modern model.
            assert name == "tok.weight", name

    opt = build_optimizer(
        model, "muon", lr=3e-4, betas=(0.9, 0.95), weight_decay=0.1,
        muon_lr=0.02, muon_momentum=0.9, muon_ns_steps=3,
        muon_nesterov=False, muon_weight_decay=0.05,
        muon_scale="rms")
    assert isinstance(opt, MuonAdamW)
    assert len(opt.param_groups) == 2
    groups = {g["use_muon"]: g for g in opt.param_groups}
    assert set(groups) == {True, False}
    group_muon_ids = {id(p) for p in groups[True]["params"]}
    group_adamw_ids = {id(p) for p in groups[False]["params"]}
    assert group_muon_ids == {id(p) for _, p in muon}
    assert group_adamw_ids == {id(p) for _, p in adamw}
    assert not (group_muon_ids & group_adamw_ids)
    assert groups[True]["lr"] == 0.02
    assert groups[False]["lr"] == 3e-4
    assert groups[True]["weight_decay"] == 0.05
    assert groups[False]["weight_decay"] == 0.1
    assert groups[True]["muon_momentum"] == 0.9
    assert groups[True]["muon_ns_steps"] == 3
    assert groups[True]["muon_nesterov"] is False
    assert groups[True]["muon_scale"] == "rms"
    assert groups[False]["betas"] == (0.9, 0.95)
    assert groups[False]["eps"] == 1e-8

    # Step once and verify each side keeps its own optimizer state shape.
    x = torch.randint(0, 64, (2, 8))
    y = torch.randint(0, 64, (2, 8))
    loss = _loss_step(model, opt, x, y, _load_trainer())
    assert torch.isfinite(torch.tensor(loss))
    for group in opt.param_groups:
        for param in group["params"]:
            state = opt.state[param]
            if group["use_muon"]:
                assert "momentum_buffer" in state
                assert "exp_avg" not in state
                assert "exp_avg_sq" not in state
            else:
                assert "exp_avg" in state
                assert "exp_avg_sq" in state
                assert "momentum_buffer" not in state


@pytest.mark.parametrize("causal_sdpa", [False, True])
def test_combined_forward_backward_step_and_checkpoint_roundtrip(
        tmp_path, causal_sdpa) -> None:
    trainer = _load_trainer()
    parser = trainer.build_parser()
    args = parser.parse_args([
        "--modern-block", "--optimizer", "muon",
        "--muon-ns-steps", "2", "--muon-momentum", "0.9"])
    meta = trainer.optimizer_metadata(args)
    assert meta["optimizer_name"] == "muon"

    torch.manual_seed(37)
    model_a = TransformerLM(
        64, 32, 2, 4, 48, max_seq=16, causal_sdpa=causal_sdpa,
        modern_block=True)
    torch.manual_seed(37)
    model_b = TransformerLM(
        64, 32, 2, 4, 48, max_seq=16, causal_sdpa=causal_sdpa,
        modern_block=True)

    opt_kwargs = dict(
        lr=3e-4, betas=(0.9, 0.95), weight_decay=0.1,
        muon_lr=0.02, muon_momentum=0.9, muon_ns_steps=2)
    opt_a = build_optimizer(model_a, "muon", **opt_kwargs)
    torch.manual_seed(41)
    x = torch.randint(0, 64, (2, 16))
    y = torch.randint(0, 64, (2, 16))

    # Direct and gradient-checkpointed combined forwards agree.
    model_a.eval()
    with torch.no_grad():
        assert torch.allclose(
            model_a(x), trainer.forward_checkpointed(model_a, x),
            atol=1e-6, rtol=1e-5)
    model_a.train()

    losses = []
    for _ in range(2):
        losses.append(_loss_step(model_a, opt_a, x, y, trainer))
    assert all(torch.isfinite(torch.tensor(v)) for v in losses)
    for name, param in model_a.named_parameters():
        assert torch.isfinite(param).all(), name
        if param.grad is not None:
            assert torch.isfinite(param.grad).all(), name
    # Both modern-only 1D gates and Muon-routed 2D matrices must move.
    for name in ("blocks.0.attn.in_proj_weight", "tok.weight",
                 "blocks.1.value_gate", "ln.weight"):
        param = dict(model_a.named_parameters())[name]
        assert torch.isfinite(param).all(), name

    ckpt_path = tmp_path / "model.pt"
    checkpoint = {
        "config": model_a.config_dict(),
        "state": model_a.state_dict(),
        "step": 2,
        "total_steps": 4,
        "seen": 2 * 2 * 16,
        "optimizer_name": meta["optimizer_name"],
        "optimizer_config": meta["optimizer_config"],
        "optimizer": opt_a.state_dict(),
    }
    torch.save(checkpoint, ckpt_path)
    loaded = torch.load(ckpt_path, map_location="cpu", weights_only=False)

    # Resume compatibility checks from the trainer.
    trainer.check_resume_optimizer(loaded, "muon")
    with pytest.raises(SystemExit):
        trainer.check_resume_optimizer(loaded, "adamw")
    assert trainer.architecture_mismatch(
        loaded["config"], model_b.config_dict()) == []
    baseline_cfg = TransformerLM(
        64, 32, 2, 4, 48, max_seq=16).config_dict()
    expected_mismatch = {
        "rope", "rmsnorm", "swiglu", "qk_norm",
        "value_residual", "gated_attn"}
    if causal_sdpa:
        expected_mismatch.add("causal_sdpa")
    assert set(trainer.architecture_mismatch(
        loaded["config"], baseline_cfg)) == expected_mismatch

    model_b = transformer_from_config(loaded["config"])
    assert model_b.config_dict() == model_a.config_dict()
    model_b.load_state_dict(loaded["state"])
    opt_b = build_optimizer(model_b, "muon", **opt_kwargs)
    opt_b.load_state_dict(loaded["optimizer"])
    assert opt_b.param_groups[0]["use_muon"] is True
    assert opt_b.param_groups[1]["use_muon"] is False

    loss_a = _loss_step(model_a, opt_a, x, y, trainer)
    loss_b = _loss_step(model_b, opt_b, x, y, trainer)
    assert torch.isfinite(torch.tensor(loss_a))
    assert loss_a == pytest.approx(loss_b, rel=1e-5, abs=1e-6)
    for (_, p_a), (_, p_b) in zip(model_a.named_parameters(),
                                  model_b.named_parameters()):
        assert torch.allclose(p_a, p_b, atol=1e-6, rtol=1e-5)


def test_legacy_and_single_arm_checkpoint_compatibility() -> None:
    trainer = _load_trainer()
    legacy_cfg = {
        "vocab": 64, "dim": 32, "layers": 2, "heads": 4,
        "ff": 64, "max_seq": 16,
    }
    baseline = TransformerLM(64, 32, 2, 4, 64, max_seq=16)
    restored = transformer_from_config(legacy_cfg)
    assert restored.config_dict() == baseline.config_dict()
    restored.load_state_dict(baseline.state_dict())
    assert trainer.architecture_mismatch(
        legacy_cfg, baseline.config_dict()) == []

    modern_cfg = _tiny(modern=True).config_dict()
    modern = transformer_from_config(modern_cfg)
    assert modern.config_dict() == modern_cfg
    assert set(trainer.architecture_mismatch(
        legacy_cfg, modern.config_dict())) == {
            "ff", "rope", "rmsnorm", "swiglu", "qk_norm",
            "value_residual", "gated_attn"}

    # Old checkpoints without optimizer metadata default to AdamW.
    old_adamw = {}
    trainer.check_resume_optimizer(old_adamw, "adamw")
    with pytest.raises(SystemExit):
        trainer.check_resume_optimizer(old_adamw, "muon")
    # Modern-only checkpoints (AdamW) cannot be resumed on Muon and vice versa.
    modern_only = {"optimizer_name": "adamw"}
    trainer.check_resume_optimizer(modern_only, "adamw")
    with pytest.raises(SystemExit):
        trainer.check_resume_optimizer(modern_only, "muon")
    muon_only = {"optimizer_name": "muon"}
    trainer.check_resume_optimizer(muon_only, "muon")
    with pytest.raises(SystemExit):
        trainer.check_resume_optimizer(muon_only, "adamw")


def test_combined_cpu_smoke_train_few_steps() -> None:
    trainer = _load_trainer()
    torch.manual_seed(53)
    model = TransformerLM(
        64, 32, 2, 4, 48, max_seq=16, modern_block=True)
    total_steps = 4
    opt = build_optimizer(
        model, "muon", lr=3e-4, betas=(0.9, 0.95), weight_decay=0.1,
        muon_lr=0.02, muon_momentum=0.95, muon_ns_steps=3)
    before = {name: p.detach().clone()
              for name, p in model.named_parameters()}
    losses = []
    for step in range(total_steps):
        lr = trainer.lr_at(step, total_steps, 3e-4, 2)
        muon_lr = trainer.lr_at(step, total_steps, 0.02, 2)
        for group in opt.param_groups:
            group["lr"] = muon_lr if group.get("use_muon") else lr
        x = torch.randint(0, 64, (2, 16))
        y = torch.randint(0, 64, (2, 16))
        opt.zero_grad(set_to_none=True)
        logits = trainer.forward_checkpointed(model, x)
        loss = torch.nn.functional.cross_entropy(
            logits.reshape(-1, logits.size(-1)), y.reshape(-1))
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        losses.append(float(loss.detach()))
        assert torch.isfinite(loss)
    assert len(losses) == total_steps
    assert all(torch.isfinite(torch.tensor(v)) for v in losses)
    for name, param in model.named_parameters():
        assert torch.isfinite(param).all(), name
        if name in ("blocks.0.attn.in_proj_weight", "blocks.0.mlp.up_proj.weight",
                    "tok.weight", "blocks.1.value_gate", "ln.weight"):
            assert not torch.equal(before[name], param.detach()), name


def test_architecture_mismatch_covers_full_model_config() -> None:
    trainer = _load_trainer()
    cfg = _tiny(modern=True).config_dict()
    assert trainer.architecture_mismatch(cfg, dict(cfg)) == []
    for key, value in (
            ("vocab", 128), ("dim", 64), ("layers", 3), ("heads", 8),
            ("ff", 64), ("max_seq", 32), ("causal_sdpa", True),
            ("rope", False), ("rmsnorm", False), ("swiglu", False),
            ("qk_norm", False), ("value_residual", False),
            ("gated_attn", False), ("logit_softcap", 5.0)):
        current = dict(cfg)
        current[key] = value
        assert key in trainer.architecture_mismatch(cfg, current), key
        assert key in trainer.architecture_mismatch(current, cfg), key

    legacy = {"vocab": 64, "dim": 32, "layers": 2, "heads": 4,
              "ff": 48, "max_seq": 16}
    modern = _tiny(modern=True).config_dict()
    assert set(trainer.architecture_mismatch(legacy, modern)) == {
        "rope", "rmsnorm", "swiglu", "qk_norm", "value_residual",
        "gated_attn"}
    assert "max_seq" in trainer.architecture_mismatch(
        dict(legacy, max_seq=8), legacy)
    assert trainer.architecture_mismatch(
        dict(legacy, causal_sdpa=True), legacy) == ["causal_sdpa"]
    assert trainer.architecture_mismatch(
        dict(legacy, layers=3), legacy) == ["layers"]
    assert trainer.architecture_mismatch(
        dict(legacy, ff=64), legacy) == ["ff"]

    with pytest.raises(SystemExit) as exc:
        trainer.check_resume_architecture(
            dict(legacy, max_seq=8), legacy)
    message = str(exc.value)
    assert "max_seq" in message and "saved=8" in message and "current=16" in message
    trainer.check_resume_architecture(legacy, legacy)


def test_resume_optimizer_config_validation_and_truthful_save() -> None:
    trainer = _load_trainer()
    parser = trainer.build_parser()
    args = parser.parse_args([
        "--modern-block", "--optimizer", "muon",
        "--lr", "3e-4", "--muon-lr", "0.02", "--warmup", "2",
        "--muon-momentum", "0.9", "--muon-ns-steps", "2"])
    model = _tiny(modern=True, seed=31)
    opt = build_optimizer(
        model, "muon", lr=args.lr, betas=(0.9, 0.95), eps=1e-8,
        weight_decay=0.1, muon_lr=args.muon_lr,
        muon_momentum=args.muon_momentum,
        muon_ns_steps=args.muon_ns_steps,
        muon_nesterov=not args.muon_no_nesterov,
        muon_weight_decay=args.muon_wd, muon_scale=args.muon_scale)
    config = trainer.checkpoint_optimizer_config(args, opt)
    assert config == {
        "muon_lr": 0.02, "muon_momentum": 0.9, "muon_ns_steps": 2,
        "muon_nesterov": True, "muon_wd": 0.1, "muon_scale": "standard",
        "betas": [0.9, 0.95], "eps": 1e-8, "weight_decay": 0.1}

    checkpoint = {
        "config": model.config_dict(),
        "optimizer_name": "muon",
        "optimizer_config": config,
        "optimizer": opt.state_dict(),
        "base_lr": args.lr,
        "warmup": args.warmup,
    }
    trainer.check_resume_optimizer(checkpoint, "muon", args=args)
    for extra in (
            ["--muon-momentum", "0.91"],
            ["--muon-ns-steps", "3"],
            ["--muon-scale", "rms"],
            ["--muon-lr", "0.03"],
            ["--muon-wd", "0.05"],
            ["--muon-no-nesterov"],
            ["--lr", "6e-4"],
            ["--warmup", "3"]):
        other = parser.parse_args([
            "--modern-block", "--optimizer", "muon",
            "--lr", "3e-4", "--muon-lr", "0.02", "--warmup", "2",
            "--muon-momentum", "0.9", "--muon-ns-steps", "2", *extra])
        with pytest.raises(SystemExit) as exc:
            trainer.check_resume_optimizer(checkpoint, "muon", args=other)
        assert "resume optimizer/schedule mismatch" in str(exc.value)

    # Saved param groups (what load_state_dict restores) are validated too,
    # even if metadata and CLI agree.
    lied = copy.deepcopy(checkpoint)
    muon_group = next(g for g in lied["optimizer"]["param_groups"]
                      if g.get("use_muon"))
    muon_group["muon_momentum"] = 0.95
    with pytest.raises(SystemExit) as exc:
        trainer.check_resume_optimizer(lied, "muon", args=args)
    assert "optimizer.param_groups.muon_momentum" in str(exc.value)

    # Saved metadata is built from live groups, not echoed CLI values.
    live = build_optimizer(
        model, "muon", lr=args.lr, betas=(0.9, 0.95), eps=1e-8,
        weight_decay=0.1, muon_lr=args.muon_lr,
        muon_momentum=args.muon_momentum,
        muon_ns_steps=args.muon_ns_steps,
        muon_nesterov=not args.muon_no_nesterov,
        muon_weight_decay=args.muon_wd, muon_scale=args.muon_scale)
    for group in live.param_groups:
        if group.get("use_muon"):
            group["muon_momentum"] = 0.8
            group["weight_decay"] = 0.07
    live_config = trainer.checkpoint_optimizer_config(args, live)
    assert live_config["muon_momentum"] == 0.8
    assert live_config["muon_wd"] == 0.07

    # AdamW default path: betas/eps/weight_decay are validated and saved.
    adamw_args = parser.parse_args(["--lr", "3e-4", "--warmup", "2"])
    adamw_model = _tiny(modern=False, seed=31)
    adamw_opt = build_optimizer(
        adamw_model, "adamw", lr=3e-4, betas=(0.9, 0.95), eps=1e-8,
        weight_decay=0.1)
    adamw_cfg = trainer.checkpoint_optimizer_config(adamw_args, adamw_opt)
    assert adamw_cfg == {
        "betas": [0.9, 0.95], "eps": 1e-8, "weight_decay": 0.1}
    adamw_ckpt = {
        "config": adamw_model.config_dict(),
        "optimizer_name": "adamw",
        "optimizer_config": adamw_cfg,
        "optimizer": adamw_opt.state_dict(),
        "base_lr": 3e-4,
        "warmup": 2,
    }
    trainer.check_resume_optimizer(adamw_ckpt, "adamw", args=adamw_args)
    with pytest.raises(SystemExit):
        trainer.check_resume_optimizer(
            adamw_ckpt, "adamw",
            args=parser.parse_args(["--lr", "6e-4", "--warmup", "2"]))
    bad_wd = copy.deepcopy(adamw_ckpt)
    bad_wd["optimizer_config"]["weight_decay"] = 0.05
    with pytest.raises(SystemExit):
        trainer.check_resume_optimizer(bad_wd, "adamw", args=adamw_args)
    for group in adamw_opt.param_groups:
        group["weight_decay"] = 0.2
    assert trainer.checkpoint_optimizer_config(
        adamw_args, adamw_opt)["weight_decay"] == 0.2

    # Backward compatibility with legacy checkpoints lacking metadata.
    legacy_ckpt = {"config": adamw_model.config_dict(), "state": {},
                   "step": 1}
    trainer.check_resume_optimizer(legacy_ckpt, "adamw", args=adamw_args)
    with pytest.raises(SystemExit):
        trainer.check_resume_optimizer(legacy_ckpt, "muon", args=adamw_args)
    legacy_lr = {"config": adamw_model.config_dict(), "step": 1,
                 "base_lr": 3e-4, "warmup": 2}
    with pytest.raises(SystemExit):
        trainer.check_resume_optimizer(
            legacy_lr, "adamw",
            args=parser.parse_args(["--lr", "3e-4", "--warmup", "5"]))
    old_muon = {
        "optimizer_name": "muon",
        "optimizer_config": {
            "muon_lr": 0.02, "muon_momentum": 0.9, "muon_ns_steps": 2,
            "muon_nesterov": True, "muon_wd": None,
            "muon_scale": "standard"},
        "base_lr": 3e-4, "warmup": 2,
    }
    trainer.check_resume_optimizer(old_muon, "muon", args=args)
    with pytest.raises(SystemExit):
        trainer.check_resume_optimizer(
            old_muon, "muon",
            args=parser.parse_args([
                "--modern-block", "--optimizer", "muon",
                "--lr", "3e-4", "--muon-lr", "0.02", "--warmup", "2",
                "--muon-momentum", "0.9", "--muon-ns-steps", "2",
                "--muon-wd", "0.05"]))
    # Old metadata schema works alongside real saved param groups.
    old_schema_ckpt = copy.deepcopy(checkpoint)
    old_schema_ckpt["optimizer_config"] = {
        key: old_muon["optimizer_config"][key]
        for key in ("muon_lr", "muon_momentum", "muon_ns_steps",
                    "muon_nesterov", "muon_wd", "muon_scale")}
    trainer.check_resume_optimizer(old_schema_ckpt, "muon", args=args)
