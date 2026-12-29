"""Unit tests for opt-in cross-layer residual depth mixing (TransformerLM).

Covers flag-off bit-identical behavior, exact CPU parameter counts at the
pinned Modern+Muon 63M geometry, zero-init baseline equality, causality,
gradient flow to depth-mix parameters, serialization/config/resume validation,
forward_checkpointed parity, Muon routing exclusion, and a tiny CPU train step.
"""
from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import torch

from atomzero.muon import (
    build_optimizer,
    is_muon_parameter,
    route_parameters,
)
from atomzero.transformer import TransformerLM
from research.train_dense_lm import (
    architecture_mismatch,
    build_parser,
    check_resume_architecture,
    forward_checkpointed,
)

REPO = Path(__file__).resolve().parents[1]
BASE_COMMIT = "564251143d355987b07fc840992431879d4d6c59"
CONTROL_PARAMS = 63027047
STATIC_PARAMS = 63048551
DYNAMIC_PARAMS = 63048579
DENSE_PARAMS = 63389184


def _modern_model(vocab=8192, dim=768, layers=8, heads=12, ff=2048,
                  max_seq=512, depth_mix="none", seed=0):
    torch.manual_seed(seed)
    return TransformerLM(
        vocab, dim, layers, heads, ff, max_seq=max_seq, causal_sdpa=True,
        modern_block=True, depth_mix=depth_mix)


def _tiny_model(depth_mix="none", seed=7, layers=4, modern=True):
    torch.manual_seed(seed)
    return TransformerLM(
        64, 32, layers, 4, 64, max_seq=16, causal_sdpa=True,
        modern_block=modern, depth_mix=depth_mix)


def test_flag_off_is_bit_identical_to_default_and_pinned_base():
    # Same seed with depth_mix omitted vs explicit "none" -> identical init,
    # state-dict keys, config (except absent default key normalized) and logits.
    torch.manual_seed(11)
    default = TransformerLM(64, 32, 4, 4, 64, max_seq=16,
                            causal_sdpa=True, modern_block=True)
    explicit = _tiny_model("none", seed=11, layers=4)
    assert list(default.state_dict().keys()) == list(
        explicit.state_dict().keys())
    assert all("depth_mix" not in k for k in explicit.state_dict())
    assert default.config_dict()["depth_mix"] == "none"
    assert explicit.config_dict()["depth_mix"] == "none"
    assert sum(p.numel() for p in default.parameters()) == sum(
        p.numel() for p in explicit.parameters())
    x = torch.randint(0, 64, (2, 9))
    default.eval()
    explicit.eval()
    with torch.no_grad():
        assert torch.equal(default(x), explicit(x))
    # Param counts at pinned geometry: control unchanged, dense baseline unchanged.
    control = _modern_model(depth_mix="none", seed=0)
    assert sum(p.numel() for p in control.parameters()) == CONTROL_PARAMS
    assert not any("depth_mix" in k for k in control.state_dict())
    dense = TransformerLM(8192, 768, 8, 12, 3072, max_seq=512,
                          causal_sdpa=True)
    assert sum(p.numel() for p in dense.parameters()) == DENSE_PARAMS


def test_flag_off_matches_pre_change_commit_blobs(tmp_path: Path):
    # Static + dynamic parity with the pre-feature commit 56425114: build tiny
    # control model from both trees with same seed and compare exact logits,
    # state-dict keys and parameter count.
    try:
        res = subprocess.run(
            ["git", "-C", str(REPO), "cat-file", "-e",
             f"{BASE_COMMIT}^{{commit}}"],
            capture_output=True, text=True, timeout=60)
        if res.returncode != 0:
            pytest.skip("base commit 56425114 not available")
    except Exception:  # noqa: BLE001
        pytest.skip("git unavailable")
    old_src = tmp_path / "old_src"
    for rel in ("src/atomzero/__init__.py", "src/atomzero/transformer.py",
                "src/atomzero/gated_deltanet.py", "src/atomzero/muon.py",
                "src/atomzero/lora.py", "src/atomzero/ttt_memory.py"):
        show = subprocess.run(
            ["git", "-C", str(REPO), "show", f"{BASE_COMMIT}:{rel}"],
            capture_output=True, text=True, encoding="utf-8", timeout=60)
        assert show.returncode == 0, rel
        dest = old_src / rel[len("src/"):]
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(show.stdout, encoding="utf-8", newline="\n")
    script = r'''
import json, sys, torch
from atomzero.transformer import TransformerLM
from atomzero.muon import route_parameters
out = {}
torch.manual_seed(21)
m = TransformerLM(96, 32, 4, 4, 64, max_seq=32, causal_sdpa=True,
                  modern_block=True)
gen = torch.Generator().manual_seed(4)
x = torch.randint(0, 96, (2, 11), generator=gen)
m.eval()
with torch.no_grad():
    y = m(x).double()
out["keys"] = list(m.state_dict().keys())
out["params"] = sum(p.numel() for p in m.parameters())
out["sum"] = float(y.sum())
out["abs_sum"] = float(y.abs().sum())
out["head"] = [float(v) for v in y[0, 0, :8]]
mu, ad = route_parameters(m)
out["muon_names"] = [n for n, _ in mu]
out["adamw_names"] = [n for n, _ in ad]
print(json.dumps(out))
'''
    env_old = dict(os.environ)
    env_old["PYTHONPATH"] = str(old_src)
    env_new = dict(os.environ)
    env_new["PYTHONPATH"] = os.pathsep.join(
        [str(REPO / "src"), str(REPO)])
    r_old = subprocess.run([sys.executable, "-c", script],
                           capture_output=True, text=True, env=env_old,
                           timeout=180)
    r_new = subprocess.run([sys.executable, "-c", script],
                           capture_output=True, text=True, env=env_new,
                           timeout=180)
    assert r_old.returncode == 0, r_old.stderr
    assert r_new.returncode == 0, r_new.stderr
    old = json.loads(r_old.stdout.strip().splitlines()[-1])
    new = json.loads(r_new.stdout.strip().splitlines()[-1])
    assert old == new


def test_exact_cpu_param_counts_and_layer_counts():
    control = _modern_model(depth_mix="none", seed=0)
    assert sum(p.numel() for p in control.parameters()) == CONTROL_PARAMS
    static = _modern_model(depth_mix="static_vec", seed=0)
    assert sum(p.numel() for p in static.parameters()) == STATIC_PARAMS
    assert STATIC_PARAMS - CONTROL_PARAMS == 21504
    assert isinstance(static.depth_mix_static, torch.nn.Parameter)
    assert tuple(static.depth_mix_static.shape) == (28, 768)
    assert static.depth_mix_static.numel() == 28 * 768 == 21504
    assert static.depth_mix_dynamic is None
    assert float(static.depth_mix_static.detach().abs().sum()) == 0.0
    # 28 ordered prior-layer pairs for 8 layers: sum_{idx=1..7} idx.
    assert sum(range(1, 8)) == 28

    dynamic = _modern_model(depth_mix="dynamic_scalar", seed=0)
    assert sum(p.numel() for p in dynamic.parameters()) == DYNAMIC_PARAMS
    assert DYNAMIC_PARAMS - CONTROL_PARAMS == 21532
    assert dynamic.depth_mix_static is None
    assert isinstance(dynamic.depth_mix_dynamic, torch.nn.ModuleList)
    assert len(dynamic.depth_mix_dynamic) == 7
    expected_weight = 0
    expected_bias = 0
    for idx, layer in enumerate(dynamic.depth_mix_dynamic, start=1):
        assert isinstance(layer, torch.nn.Linear)
        assert layer.in_features == 768
        assert layer.out_features == idx
        assert tuple(layer.weight.shape) == (idx, 768)
        assert tuple(layer.bias.shape) == (idx,)
        assert float(layer.weight.abs().sum()) == 0.0
        assert float(layer.bias.abs().sum()) == 0.0
        expected_weight += idx * 768
        expected_bias += idx
    assert expected_weight == 768 * 28 == 21504
    assert expected_bias == 28
    # State-dict parameter counts (unique excluding tied head, via model params).
    depth_params = [p for n, p in dynamic.named_parameters()
                    if "depth_mix" in n]
    assert len(depth_params) == 14
    assert sum(p.numel() for p in depth_params) == 21532


def test_zero_init_baseline_equality_tiny_models():
    x = torch.randint(0, 64, (2, 11))
    torch.manual_seed(5)
    control = _tiny_model("none", seed=5)
    for depth_mix in ("static_vec", "dynamic_scalar"):
        cand = _tiny_model(depth_mix, seed=5)
        # Shared parameters initialized identically; depth-mix params all zero.
        for name, p in control.state_dict().items():
            assert torch.equal(p, cand.state_dict()[name]), (depth_mix, name)
        for name, p in cand.named_parameters():
            if "depth_mix" in name:
                assert float(p.detach().abs().sum()) == 0.0, name
        control.eval()
        cand.eval()
        with torch.no_grad():
            y_c = control(x)
            y_k = cand(x)
        assert torch.equal(y_c, y_k), depth_mix
        # RNG state after init is also preserved for candidate construction.
        torch.manual_seed(9)
        TransformerLM(64, 32, 4, 4, 64, max_seq=16, causal_sdpa=True,
                      modern_block=True, depth_mix="none")
        ref_state = torch.get_rng_state()
        torch.manual_seed(9)
        TransformerLM(64, 32, 4, 4, 64, max_seq=16, causal_sdpa=True,
                      modern_block=True, depth_mix=depth_mix)
        got_state = torch.get_rng_state()
        assert torch.equal(ref_state, got_state), depth_mix


def test_causality_for_both_depth_mix_variants():
    torch.manual_seed(31)
    base = torch.randint(0, 64, (2, 10))
    changed = base.clone()
    changed[:, 6:] = (changed[:, 6:] + 17) % 64
    for depth_mix in ("static_vec", "dynamic_scalar"):
        model = _tiny_model(depth_mix, seed=3)
        # Make depth-mix parameters nonzero so mixing is actually exercised.
        with torch.no_grad():
            if depth_mix == "static_vec":
                model.depth_mix_static.normal_(std=0.05)
            else:
                for layer in model.depth_mix_dynamic:
                    layer.weight.normal_(std=0.05)
                    layer.bias.normal_(std=0.05)
        model.eval()
        with torch.no_grad():
            y1 = model(base)
            y2 = model(changed)
            # Direct and checkpointed paths both causal.
            y1c = forward_checkpointed(model, base)
            y2c = forward_checkpointed(model, changed)
        assert torch.allclose(y1[:, :6], y2[:, :6], atol=0, rtol=0)
        assert torch.allclose(y1c[:, :6], y2c[:, :6], atol=0, rtol=0)
        # Changing future tokens does affect later logits.
        assert not torch.equal(y1[:, 6:], y2[:, 6:])
        # Changing only the past affects future too (sanity).
        assert not torch.equal(y1, model(torch.cat(
            [base[:, :3], (base[:, 3:] + 1) % 64], dim=1)))


def test_forward_checkpointed_exact_parity_and_grad():
    x = torch.randint(0, 64, (2, 8))
    for depth_mix in ("none", "static_vec", "dynamic_scalar"):
        model = _tiny_model(depth_mix, seed=13)
        with torch.no_grad():
            if depth_mix == "static_vec":
                model.depth_mix_static.normal_(std=0.03)
            elif depth_mix == "dynamic_scalar":
                for layer in model.depth_mix_dynamic:
                    layer.weight.normal_(std=0.03)
                    layer.bias.normal_(std=0.03)
        model.eval()
        with torch.no_grad():
            direct = model(x)
            ckpt = forward_checkpointed(model, x)
        assert torch.equal(direct, ckpt), depth_mix
        # With gradients enabled in train mode, checkpointed backward matches
        # direct backward (same gradients for shared and depth-mix params).
        model.train()
        direct = model(x)
        loss_d = direct.float().pow(2).mean()
        loss_d.backward()
        grads_d = {n: (p.grad.clone() if p.grad is not None else None)
                   for n, p in model.named_parameters()}
        model.zero_grad(set_to_none=True)
        ckpt = forward_checkpointed(model, x)
        loss_c = ckpt.float().pow(2).mean()
        loss_c.backward()
        assert torch.allclose(loss_d.detach(), loss_c.detach(), atol=0, rtol=0)
        for n, p in model.named_parameters():
            gd = grads_d[n]
            if gd is None:
                assert p.grad is None, (depth_mix, n)
            else:
                assert torch.allclose(gd, p.grad, atol=0, rtol=0), (
                    depth_mix, n)


def test_gradients_reach_depth_mix_params_and_step_updates_them():
    x = torch.randint(0, 64, (2, 9))
    y = torch.randint(0, 64, (2, 9))
    for depth_mix in ("static_vec", "dynamic_scalar"):
        model = _tiny_model(depth_mix, seed=17, layers=8)
        opt = build_optimizer(
            model, "muon", lr=6e-4, muon_lr=0.02, muon_momentum=0.95,
            muon_ns_steps=5, muon_weight_decay=0.1, muon_scale="standard")
        logits0 = model(x)
        loss = torch.nn.functional.cross_entropy(
            logits0.reshape(-1, 64), y.reshape(-1))
        loss.backward()
        depth_named = [(n, p) for n, p in model.named_parameters()
                       if "depth_mix" in n]
        assert depth_named
        for name, p in depth_named:
            assert p.grad is not None, name
            assert torch.isfinite(p.grad).all(), name
            assert float(p.grad.abs().sum()) > 0.0, name
        with torch.no_grad():
            before = {n: p.detach().clone() for n, p in depth_named}
        opt.step()
        opt.zero_grad(set_to_none=True)
        for name, p in depth_named:
            assert not torch.equal(before[name], p.detach()), name
            assert torch.isfinite(p).all(), name
        # After one optimizer step the skip parameters are nonzero; logits
        # differ from the zero-mix baseline.
        model.eval()
        with torch.no_grad():
            logits1 = model(x)
        assert not torch.equal(logits0.detach(), logits1)
        assert torch.isfinite(logits1).all()


def test_config_serialization_from_config_and_resume_mismatch():
    for depth_mix in ("none", "static_vec", "dynamic_scalar"):
        model = _tiny_model(depth_mix, seed=23)
        cfg = model.config_dict()
        assert cfg["depth_mix"] == depth_mix
        rebuilt = TransformerLM.from_config(copy.deepcopy(cfg))
        assert rebuilt.depth_mix == depth_mix
        assert rebuilt.config_dict() == cfg
        rebuilt.load_state_dict(model.state_dict())
        x = torch.randint(0, 64, (2, 6))
        model.eval()
        rebuilt.eval()
        with torch.no_grad():
            assert torch.equal(model(x), rebuilt(x))
        # roundtrip via json config (as eval_pretrain/transformer_from_config)
        rebuilt2 = TransformerLM.from_config(json.loads(json.dumps(cfg)))
        assert rebuilt2.depth_mix == depth_mix
        assert sum(p.numel() for p in rebuilt2.parameters()) == sum(
            p.numel() for p in model.parameters())
    # Legacy config without depth_mix -> none.
    legacy = _tiny_model("none", seed=23).config_dict()
    legacy.pop("depth_mix")
    assert TransformerLM.from_config(legacy).depth_mix == "none"
    # Resume mismatch detection.
    base_cfg = _tiny_model("none", seed=23).config_dict()
    for depth_mix in ("static_vec", "dynamic_scalar"):
        other = _tiny_model(depth_mix, seed=23).config_dict()
        assert architecture_mismatch(base_cfg, other) == ["depth_mix"]
        assert architecture_mismatch(other, base_cfg) == ["depth_mix"]
        with pytest.raises(SystemExit) as exc:
            check_resume_architecture(base_cfg, other)
        assert "depth_mix" in str(exc.value)
    assert architecture_mismatch(base_cfg, copy.deepcopy(base_cfg)) == []
    # Missing depth_mix in saved config stays compatible with explicit none
    # (legacy) but not with an enabled variant.
    saved_legacy = copy.deepcopy(base_cfg)
    saved_legacy.pop("depth_mix")
    assert architecture_mismatch(saved_legacy, base_cfg) == []
    assert architecture_mismatch(
        saved_legacy, _tiny_model("static_vec", seed=23).config_dict()
    ) == ["depth_mix"]
    with pytest.raises(ValueError):
        _tiny_model("bogus", seed=1)


def test_trainer_parser_accepts_depth_mix_and_rejects_invalid():
    parser = build_parser()
    base = ["--dim", "768", "--layers", "8", "--heads", "12", "--ff", "2048"]
    args = parser.parse_args(base)
    assert args.depth_mix == "none"
    for choice in ("none", "static_vec", "dynamic_scalar"):
        args = parser.parse_args(base + ["--depth-mix", choice])
        assert args.depth_mix == choice
    with pytest.raises(SystemExit):
        parser.parse_args(base + ["--depth-mix", "bogus"])


def test_muon_routing_excludes_depth_mix_and_baseline_unchanged():
    control = _modern_model(depth_mix="none", seed=0)
    mu_c, ad_c = route_parameters(control)
    assert len(mu_c) == 48 and len(ad_c) == 65
    assert not any("depth_mix" in n for n, _ in mu_c + ad_c)
    # Known baseline Muon names subset / routing unchanged.
    assert [n for n, _ in mu_c] == [
        f"blocks.{i}.{sub}" for i in range(8)
        for sub in ("attn.in_proj_weight", "attn.out_proj.weight",
                    "mlp.gate_proj.weight", "mlp.up_proj.weight",
                    "mlp.down_proj.weight", "attn_gate.weight")]
    assert "tok.weight" in {n for n, _ in ad_c}
    assert "head.weight" not in {n for n, _ in ad_c}  # tied, one entry only
    opt_c = build_optimizer(
        control, "muon", lr=6e-4, muon_lr=0.02, muon_momentum=0.95,
        muon_ns_steps=5, muon_weight_decay=0.1, muon_scale="standard")
    assert len(opt_c.param_groups) == 2
    assert [len(g["params"]) for g in opt_c.param_groups] == [48, 65]
    assert [bool(g.get("use_muon")) for g in opt_c.param_groups] == [
        True, False]

    for depth_mix, expect_adamw in (("static_vec", 66),
                                   ("dynamic_scalar", 79)):
        model = _modern_model(depth_mix=depth_mix, seed=0)
        mu, ad = route_parameters(model)
        mu_names = [n for n, _ in mu]
        ad_names = [n for n, _ in ad]
        depth_names = [n for n, _ in model.named_parameters()
                       if "depth_mix" in n]
        assert depth_names and all(n in ad_names for n in depth_names)
        assert not any("depth_mix" in n for n in mu_names)
        assert len(mu) == 48 and len(ad) == expect_adamw
        for name, p in model.named_parameters():
            if "depth_mix" in name:
                assert is_muon_parameter(name, p) is False
        opt = build_optimizer(
            model, "muon", lr=6e-4, muon_lr=0.02, muon_momentum=0.95,
            muon_ns_steps=5, muon_weight_decay=0.1, muon_scale="standard")
        assert len(opt.param_groups) == 2
        assert [len(g["params"]) for g in opt.param_groups] == [
            48, expect_adamw]
        muon_params = {id(p) for p in opt.param_groups[0]["params"]}
        adamw_params = {id(p) for p in opt.param_groups[1]["params"]}
        for name, p in model.named_parameters():
            if "depth_mix" in name:
                assert id(p) in adamw_params and id(p) not in muon_params


def test_tiny_cpu_train_step_finite_for_all_depth_mix_modes():
    x = torch.randint(0, 64, (2, 8))
    y = torch.randint(0, 64, (2, 8))
    for depth_mix in ("none", "static_vec", "dynamic_scalar"):
        model = _tiny_model(depth_mix, seed=29, layers=4)
        opt = build_optimizer(
            model, "muon", lr=6e-4, muon_lr=0.02, muon_momentum=0.95,
            muon_ns_steps=5, muon_weight_decay=0.1, muon_scale="standard")
        for step in range(2):
            opt.zero_grad(set_to_none=True)
            logits = model(x)
            loss = torch.nn.functional.cross_entropy(
                logits.reshape(-1, 64), y.reshape(-1))
            assert torch.isfinite(loss), (depth_mix, step)
            loss.backward()
            grads = [p.grad for p in model.parameters()
                     if p.grad is not None]
            assert grads and all(torch.isfinite(g).all() for g in grads)
            opt.step()
            assert all(torch.isfinite(p).all() for p in model.parameters())
        if depth_mix != "none":
            depth_params = [p for n, p in model.named_parameters()
                            if "depth_mix" in n]
            assert any(float(p.detach().abs().sum()) > 0.0
                       for p in depth_params)
