"""Feature tests for opt-in multi-scale causal depthwise convolution.

Covers default-off bit-identical baseline behavior, causal layout/shape math
for arbitrary T, exact 63M parameter counts for the frozen arms, trunk RNG/init
parity, zero-init baseline equality, gradients reaching conv weights, Muon
routing excluding 3D conv weights, checkpoint/from_config/resume mismatch
validation, normal vs forward_checkpointed parity and a finite tiny CPU train
step.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import sys
from pathlib import Path

import pytest
import torch
import torch.nn.functional as F

from atomzero.muon import (
    build_optimizer,
    is_muon_parameter,
    newton_schulz_orthogonalize,
    route_parameters,
)
from atomzero.transformer import (
    MS_CONV_DILATIONS,
    MS_CONV_KERNEL,
    MultiScaleCausalConv,
    TransformerLM,
)
from research import train_dense_lm as trainer

REPO = Path(__file__).resolve().parents[1]
TINY = dict(vocab=101, dim=32, layers=2, heads=2, ff=64, max_seq=16)


def tiny_model(seed: int = 7, **overrides) -> TransformerLM:
    kwargs = dict(TINY)
    kwargs.update(overrides)
    torch.manual_seed(seed)
    return TransformerLM(**kwargs)


def count_params(model: torch.nn.Module) -> int:
    return sum(p.numel() for p in model.parameters())


def causal_reference(
    x: torch.Tensor, dilations: tuple[int, ...], weights: list[torch.Tensor],
    kernel: int = MS_CONV_KERNEL,
) -> torch.Tensor:
    """Direct causal formula: out[b,t,c] = sum_d sum_k w[c,0,k]*x[b,t-(K-1-k)d,c]."""
    b, t, d = x.shape
    out = torch.zeros_like(x)
    for dilation, weight in zip(dilations, weights):
        for pos in range(t):
            for k in range(kernel):
                src = pos - (kernel - 1 - k) * dilation
                if 0 <= src < t:
                    out[:, pos, :] += x[:, src, :] * weight[:, 0, k]
    return out


# ---------------------------------------------------------------------------
# Default-off bit-identical baseline
# ---------------------------------------------------------------------------

def test_default_off_is_bit_identical_and_no_new_keys():
    off = tiny_model(seed=11, modern_block=True)
    explicit = tiny_model(seed=11, modern_block=True, ms_conv="none")
    assert off.ms_conv == "none"
    assert off.ms_conv_dilations == []
    assert off.ms_conv_kernel == MS_CONV_KERNEL == 4
    assert list(off.state_dict().keys()) == list(explicit.state_dict().keys())
    assert not any("ms_conv" in k for k in off.state_dict())
    assert all(getattr(block, "ms_conv", None) is None for block in off.blocks)
    assert off.config_dict()["ms_conv"] == "none"
    assert off.config_dict()["ms_conv_dilations"] == []
    assert off.config_dict()["ms_conv_kernel"] == 4
    # Legacy construction (without the new keyword) is identical to none.
    assert off.config_dict() == explicit.config_dict()
    x = torch.randint(0, TINY["vocab"], (2, 12), generator=torch.Generator().manual_seed(1))
    off.eval()
    explicit.eval()
    with torch.no_grad():
        a = off(x)
        b = explicit(x)
    assert torch.equal(a, b)
    assert json.dumps(off.config_dict(), sort_keys=True) == json.dumps(
        explicit.config_dict(), sort_keys=True)


def test_invalid_ms_conv_mode_rejected():
    with pytest.raises(ValueError):
        TransformerLM(**TINY, ms_conv="bogus")
    with pytest.raises(ValueError):
        TransformerLM(**TINY, ms_conv="3scale", linear_attn_ratio=0.5)


# ---------------------------------------------------------------------------
# Layout, causal padding, arbitrary T, no future leakage
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("dilations", [(1,), (1, 2, 4)])
def test_multiscale_conv_matches_causal_reference_shape_and_values(dilations):
    torch.manual_seed(3)
    conv = MultiScaleCausalConv(5, dilations)
    assert conv.dim == 5
    assert len(conv.convs) == len(dilations)
    weights = []
    with torch.no_grad():
        for module in conv.convs:
            assert module.weight.shape == (5, 1, 4)
            assert module.bias is None
            assert torch.count_nonzero(module.weight) == 0
            module.weight.copy_(torch.randn(5, 1, 4))
            weights.append(module.weight.detach().clone())
    # Arbitrary T including T < kernel (4) and T < pad length for d=4.
    for t in (1, 2, 3, 4, 5, 9, 17):
        x = torch.randn(2, t, 5)
        y = conv(x)
        assert y.shape == (2, t, 5)
        ref = causal_reference(x, dilations, weights)
        assert torch.allclose(y, ref, atol=1e-6, rtol=1e-6)


def test_multiscale_conv_causality_future_and_kernel_boundary():
    torch.manual_seed(5)
    conv = MultiScaleCausalConv(3, (4,))
    with torch.no_grad():
        conv.convs[0].weight.copy_(torch.tensor(
            [1.0, 2.0, 3.0, 4.0]).view(1, 1, 4).repeat(3, 1, 1))
    x = torch.randn(1, 20, 3)
    y = conv(x)
    # Future tokens (positions > 13) must not affect output up to position 13.
    x_future = x.clone()
    x_future[:, 14:] = torch.randn_like(x_future[:, 14:])
    y_future = conv(x_future)
    assert torch.equal(y[:, :14], y_future[:, :14])
    assert not torch.equal(y[:, 14:], y_future[:, 14:])
    # At position 13 with dilation 4, kernel 4: inputs are 13, 9, 5, 1.
    base = x.clone()
    base[:, :, :] = 0.0
    base[:, 13, :] = 1.0
    # Isolate an impulse at one source position and check the destination.
    for src, should_affect in ((1, True), (9, True), (13, True),
                               (0, False), (2, False), (17, False)):
        z = torch.zeros(1, 20, 3)
        z[:, src, :] = 1.0
        out = conv(z)
        changed = bool(out[:, 13, :].abs().max() > 0)
        assert changed is should_affect, (src, should_affect)
    # Weight orientation: newest token (t) multiplies the last tap w[..., 3].
    w = conv.convs[0].weight.detach()
    assert torch.allclose(y[:, 13, :],
                          x[:, 13, :] * w[:, 0, 3]
                          + x[:, 9, :] * w[:, 0, 2]
                          + x[:, 5, :] * w[:, 0, 1]
                          + x[:, 1, :] * w[:, 0, 0], atol=1e-6)
    # Model-level causality: modifying future tokens leaves earlier logits exact.
    model = tiny_model(seed=13, modern_block=True, ms_conv="3scale")
    with torch.no_grad():
        for block in model.blocks:
            for c in block.ms_conv.convs:
                c.weight.normal_(0, 0.2)
    model.eval()
    ids = torch.randint(0, TINY["vocab"], (1, 12),
                        generator=torch.Generator().manual_seed(9))
    ids2 = ids.clone()
    ids2[:, 8:] = torch.randint(0, TINY["vocab"], (1, 4),
                                generator=torch.Generator().manual_seed(10))
    with torch.no_grad():
        l1 = model(ids)
        l2 = model(ids2)
    assert torch.equal(l1[:, :8], l2[:, :8])
    assert not torch.equal(l1[:, 8:], l2[:, 8:])


def test_multiscale_conv_rejects_bad_layout_and_dilations():
    conv = MultiScaleCausalConv(4, (1,))
    with pytest.raises(ValueError):
        conv(torch.randn(4, 8))
    with pytest.raises(ValueError):
        conv(torch.randn(1, 4, 5))
    with pytest.raises(ValueError):
        MultiScaleCausalConv(4, ())
    with pytest.raises(ValueError):
        MultiScaleCausalConv(4, (0,))
    with pytest.raises(ValueError):
        MultiScaleCausalConv(4, (1,), kernel_size=0)


# ---------------------------------------------------------------------------
# Exact parameter counts, zero-init, RNG/init parity, step-0 logits
# ---------------------------------------------------------------------------

def test_exact_63m_parameter_counts_for_frozen_arms():
    common = dict(vocab=8192, dim=768, layers=8, heads=12, max_seq=512,
                  causal_sdpa=True, modern_block=True)
    control = TransformerLM(ff=2048, **common)
    three = TransformerLM(ff=2044, ms_conv="3scale", **common)
    local = TransformerLM(ff=2047, ms_conv="local", **common)
    assert count_params(control) == 63027047
    assert count_params(three) == 63027047
    assert count_params(local) == 63033191
    # Conv contribution math: 768*4 per dilation per block.
    assert count_params(three) - count_params(local) == -6144
    conv_three = [p for n, p in three.named_parameters() if "ms_conv" in n]
    conv_local = [p for n, p in local.named_parameters() if "ms_conv" in n]
    assert len(conv_three) == 8 * 3
    assert len(conv_local) == 8
    assert all(p.ndim == 3 and tuple(p.shape) == (768, 1, 4)
               for p in conv_three + conv_local)
    assert sum(p.numel() for p in conv_three) == 73728
    assert sum(p.numel() for p in conv_local) == 24576
    assert all(torch.count_nonzero(p) == 0 for p in conv_three + conv_local)
    assert three.config_dict()["ms_conv_dilations"] == [1, 2, 4]
    assert local.config_dict()["ms_conv_dilations"] == [1]
    assert control.config_dict()["ms_conv_dilations"] == []


@pytest.mark.parametrize("mode,expected_dilations", [
    ("3scale", [1, 2, 4]), ("local", [1]),
])
def test_zero_init_conv_does_not_shift_trunk_rng_and_step0_logits_equal(
        mode, expected_dilations):
    control = tiny_model(seed=123, modern_block=True, ff=48)
    candidate = tiny_model(seed=123, modern_block=True, ff=48, ms_conv=mode)
    # Conv weights exist, are 3D, zero-initialized; no RNG consumed by them.
    cand_sd = candidate.state_dict()
    ctrl_sd = control.state_dict()
    conv_keys = [k for k in cand_sd if "ms_conv" in k]
    assert len(conv_keys) == TINY["layers"] * len(expected_dilations)
    assert all(cand_sd[k].ndim == 3 and tuple(cand_sd[k].shape) ==
               (TINY["dim"], 1, 4) for k in conv_keys)
    assert all(torch.count_nonzero(cand_sd[k]) == 0 for k in conv_keys)
    assert [k for k in cand_sd if k not in conv_keys] == list(ctrl_sd.keys())
    for key, value in ctrl_sd.items():
        assert torch.equal(value, cand_sd[key]), key
    # Per-key init hashes match for every shared trunk tensor.
    def tensor_sha(t: torch.Tensor) -> str:
        return hashlib.sha256(
            t.detach().contiguous().cpu().numpy().tobytes()).hexdigest()
    for key, value in ctrl_sd.items():
        assert tensor_sha(value) == tensor_sha(cand_sd[key]), key
    assert tensor_sha(control.tok.weight) == tensor_sha(candidate.tok.weight)
    assert candidate.ms_conv_dilations == expected_dilations
    assert candidate.blocks[0].ms_conv is not None
    assert control.blocks[0].ms_conv is None
    # Step-0 logits exactly equal (zero conv contribution).
    control.eval()
    candidate.eval()
    x = torch.randint(0, TINY["vocab"], (2, 11),
                      generator=torch.Generator().manual_seed(17))
    with torch.no_grad():
        a = control(x)
        b = candidate(x)
    assert torch.equal(a, b)
    assert float((a - b).abs().max()) == 0.0


def test_rng_state_is_unchanged_by_conv_construction():
    torch.manual_seed(4321)
    before = torch.get_rng_state().clone()
    conv = MultiScaleCausalConv(32, (1, 2, 4))
    after = torch.get_rng_state()
    assert torch.equal(before, after)
    assert all(torch.count_nonzero(p) == 0 for p in conv.parameters())


# ---------------------------------------------------------------------------
# Gradients, Muon routing, tiny train step
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("mode", ["3scale", "local"])
def test_gradients_reach_conv_weights_after_step1_and_train_step_finite(mode):
    model = tiny_model(seed=21, modern_block=True, ms_conv=mode)
    conv_params = [(n, p) for n, p in model.named_parameters()
                   if "ms_conv" in n]
    assert conv_params
    opt = build_optimizer(model, "muon", lr=6e-4, muon_lr=0.02,
                          muon_momentum=0.95, muon_ns_steps=5,
                          muon_weight_decay=0.1, muon_scale="standard")
    ids_in = torch.randint(0, TINY["vocab"], (2, 10),
                           generator=torch.Generator().manual_seed(2))
    targets = torch.randint(0, TINY["vocab"], (2, 10),
                            generator=torch.Generator().manual_seed(3))
    model.train()
    opt.zero_grad(set_to_none=True)
    logits = model(ids_in)
    loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)),
                           targets.reshape(-1))
    assert torch.isfinite(loss)
    loss.backward()
    for name, param in conv_params:
        assert param.grad is not None, name
        assert torch.isfinite(param.grad).all(), name
        assert float(param.grad.abs().max()) > 0, name
        assert torch.count_nonzero(param.detach()) == 0
    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
    opt.step()
    opt.zero_grad(set_to_none=True)
    moved = 0
    for name, param in conv_params:
        assert torch.isfinite(param).all(), name
        if torch.count_nonzero(param.detach()) > 0:
            moved += 1
    assert moved == len(conv_params)
    # Step 2 also finite and updates conv weights again.
    before = [p.detach().clone() for _, p in conv_params]
    logits2 = model(ids_in)
    loss2 = F.cross_entropy(logits2.reshape(-1, logits2.size(-1)),
                            targets.reshape(-1))
    assert torch.isfinite(loss2)
    loss2.backward()
    assert all(torch.isfinite(p.grad).all() for _, p in conv_params)
    opt.step()
    assert any(not torch.equal(b, p.detach())
               for b, (_, p) in zip(before, conv_params))
    for p in model.parameters():
        assert torch.isfinite(p).all()


def test_muon_routing_excludes_3d_conv_and_group_counts():
    control = tiny_model(seed=31, modern_block=True, ff=48)
    three = tiny_model(seed=31, modern_block=True, ff=48, ms_conv="3scale")
    local = tiny_model(seed=31, modern_block=True, ff=48, ms_conv="local")
    mu_c, ad_c = route_parameters(control)
    mu_3, ad_3 = route_parameters(three)
    mu_l, ad_l = route_parameters(local)
    assert (len(mu_c), len(mu_3), len(mu_l)) == (len(mu_c),) * 3
    assert sum(p.numel() for _, p in mu_c) == sum(
        p.numel() for _, p in mu_3) == sum(p.numel() for _, p in mu_l)
    assert all(p.ndim == 2 for _, p in mu_3 + mu_l)
    assert not any("ms_conv" in n for n, _ in mu_3 + mu_l)
    conv_3 = {n for n, _ in ad_3 if "ms_conv" in n}
    conv_l = {n for n, _ in ad_l if "ms_conv" in n}
    assert len(conv_3) == TINY["layers"] * 3
    assert len(conv_l) == TINY["layers"]
    assert len(ad_3) - len(ad_c) == TINY["layers"] * 3
    assert len(ad_l) - len(ad_c) == TINY["layers"]
    assert all(p.ndim == 3 for n, p in three.named_parameters()
               if "ms_conv" in n)
    for name, param in three.named_parameters():
        if "ms_conv" in name:
            assert not is_muon_parameter(name, param)
            assert not is_muon_parameter(name, param.detach().reshape(-1)[:4])
    # build_optimizer puts conv params in the non-Muon group only.
    opt = build_optimizer(three, "muon", muon_lr=0.02, lr=6e-4)
    assert len(opt.param_groups) == 2
    muon_ids = {id(p) for g in opt.param_groups if g.get("use_muon")
                for p in g["params"]}
    adam_ids = {id(p) for g in opt.param_groups if not g.get("use_muon")
                for p in g["params"]}
    conv_ids = {id(p) for n, p in three.named_parameters() if "ms_conv" in n}
    assert conv_ids <= adam_ids
    assert not (conv_ids & muon_ids)
    assert len(muon_ids) == len(mu_3)
    assert len(adam_ids) == len(ad_3)
    # One Muon optimizer step succeeds (3D weights never hit Newton-Schulz).
    ids_in = torch.randint(0, TINY["vocab"], (2, 8),
                           generator=torch.Generator().manual_seed(4))
    targets = torch.randint(0, TINY["vocab"], (2, 8),
                            generator=torch.Generator().manual_seed(5))
    logits = three(ids_in)
    loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)),
                           targets.reshape(-1))
    loss.backward()
    opt.step()
    assert torch.isfinite(loss)
    assert all(torch.isfinite(p).all() for p in three.parameters())
    with pytest.raises(ValueError):
        newton_schulz_orthogonalize(torch.randn(4, 1, 2))


# ---------------------------------------------------------------------------
# forward_checkpointed parity
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("mode", ["3scale", "local"])
def test_forward_checkpointed_parity_logits_and_grads(mode):
    model = tiny_model(seed=41, modern_block=True, ms_conv=mode)
    with torch.no_grad():
        for block in model.blocks:
            for c in block.ms_conv.convs:
                c.weight.normal_(0, 0.2)
    ids_in = torch.randint(0, TINY["vocab"], (2, 12),
                           generator=torch.Generator().manual_seed(6))
    targets = torch.randint(0, TINY["vocab"], (2, 12),
                            generator=torch.Generator().manual_seed(7))
    ref_model = copy.deepcopy(model)
    model.train()
    logits = model(ids_in)
    loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)),
                           targets.reshape(-1))
    loss.backward()
    grads = {n: p.grad.detach().clone() for n, p in model.named_parameters()
             if p.grad is not None}
    ref_model.train()
    ref_model.zero_grad(set_to_none=True)
    logits_c = trainer.forward_checkpointed(ref_model, ids_in)
    loss_c = F.cross_entropy(logits_c.reshape(-1, logits_c.size(-1)),
                             targets.reshape(-1))
    loss_c.backward()
    assert torch.allclose(logits, logits_c, atol=1e-6, rtol=1e-6)
    assert torch.allclose(loss, loss_c, atol=1e-6, rtol=1e-6)
    assert grads
    for name, param in ref_model.named_parameters():
        assert name in grads, name
        assert torch.allclose(param.grad, grads[name], atol=1e-6, rtol=1e-5), name
    # eval-mode logits parity too.
    model.eval()
    ref_model.eval()
    with torch.no_grad():
        assert torch.allclose(model(ids_in),
                              trainer.forward_checkpointed(ref_model, ids_in),
                              atol=1e-6, rtol=1e-6)


def test_forward_checkpointed_legacy_dense_ms_conv_path():
    model = tiny_model(seed=51, modern_block=False, ms_conv="local")
    with torch.no_grad():
        for block in model.blocks:
            for c in block.ms_conv.convs:
                c.weight.normal_(0, 0.2)
    x = torch.randint(0, TINY["vocab"], (2, 9),
                      generator=torch.Generator().manual_seed(8))
    model.eval()
    with torch.no_grad():
        a = model(x)
        b = trainer.forward_checkpointed(model, x)
    assert torch.allclose(a, b, atol=1e-6, rtol=1e-6)


# ---------------------------------------------------------------------------
# Checkpoint save/load/from_config/resume mismatch
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("mode", ["none", "3scale", "local"])
def test_checkpoint_save_load_from_config_roundtrip(tmp_path, mode):
    model = tiny_model(seed=61, modern_block=True, ms_conv=mode)
    if mode != "none":
        with torch.no_grad():
            # Non-zero conv weights verify state roundtrip beyond zeros.
            for block in model.blocks:
                for c in block.ms_conv.convs:
                    c.weight.normal_(0, 0.1)
    cfg = model.config_dict()
    assert cfg["ms_conv"] == mode
    assert cfg["ms_conv_dilations"] == list(MS_CONV_DILATIONS[mode])
    assert cfg["ms_conv_kernel"] == 4
    path = tmp_path / "model.pt"
    torch.save({"config": cfg, "state": model.state_dict(), "step": 1}, path)
    ckpt = torch.load(path, map_location="cpu", weights_only=False)
    rebuilt = TransformerLM.from_config(ckpt["config"])
    rebuilt.load_state_dict(ckpt["state"])
    assert rebuilt.config_dict() == cfg
    assert count_params(rebuilt) == count_params(model)
    x = torch.randint(0, TINY["vocab"], (1, 9),
                      generator=torch.Generator().manual_seed(12))
    model.eval()
    rebuilt.eval()
    with torch.no_grad():
        assert torch.equal(model(x), rebuilt(x))
    if mode == "none":
        assert not any("ms_conv" in k for k in rebuilt.state_dict())


def test_legacy_config_without_ms_conv_keys_and_from_config_validation():
    cfg = tiny_model(seed=71, modern_block=True).config_dict()
    for key in ("ms_conv", "ms_conv_dilations", "ms_conv_kernel"):
        # Default-off ms_conv keys are omitted from config_dict (matching the
        # qk_conv/depth_mix contract), so tolerate their absence here.
        cfg.pop(key, None)
    legacy = TransformerLM.from_config(cfg)
    assert legacy.ms_conv == "none"
    assert legacy.ms_conv_dilations == []
    assert legacy.ms_conv_kernel == 4
    assert not any("ms_conv" in k for k in legacy.state_dict())
    good = tiny_model(seed=72, modern_block=True, ms_conv="3scale").config_dict()
    bad = copy.deepcopy(good); bad["ms_conv"] = "bogus"
    with pytest.raises(ValueError):
        TransformerLM.from_config(bad)
    bad = copy.deepcopy(good); bad["ms_conv_dilations"] = [1, 2]
    with pytest.raises(ValueError):
        TransformerLM.from_config(bad)
    bad = copy.deepcopy(good); bad["ms_conv_kernel"] = 5
    with pytest.raises(ValueError):
        TransformerLM.from_config(bad)
    bad = copy.deepcopy(good); bad["ms_conv"] = None
    with pytest.raises(ValueError):
        TransformerLM.from_config(bad)


def test_architecture_mismatch_and_resume_validation_for_ms_conv():
    control = tiny_model(seed=81, modern_block=True).config_dict()
    three = tiny_model(seed=81, modern_block=True, ms_conv="3scale").config_dict()
    local = tiny_model(seed=81, modern_block=True, ms_conv="local").config_dict()
    assert trainer.architecture_mismatch(control, control) == []
    assert trainer.architecture_mismatch(three, three) == []
    assert trainer.architecture_mismatch(local, local) == []
    assert "ms_conv" in trainer.architecture_mismatch(control, three)
    assert "ms_conv_dilations" in trainer.architecture_mismatch(control, three)
    assert "ms_conv" in trainer.architecture_mismatch(control, local)
    assert "ms_conv" in trainer.architecture_mismatch(three, local)
    assert "ms_conv_dilations" in trainer.architecture_mismatch(three, local)
    bad = copy.deepcopy(three); bad["ms_conv_kernel"] = 5
    assert "ms_conv_kernel" in trainer.architecture_mismatch(three, bad)
    # Legacy saved checkpoint (keys absent) is compatible with none, not with on.
    legacy = copy.deepcopy(control)
    for key in ("ms_conv", "ms_conv_dilations", "ms_conv_kernel"):
        legacy.pop(key, None)
    assert trainer.architecture_mismatch(legacy, control) == []
    assert "ms_conv" in trainer.architecture_mismatch(legacy, local)
    with pytest.raises(SystemExit) as exc:
        trainer.check_resume_architecture(control, local)
    assert "ms_conv" in str(exc.value)
    trainer.check_resume_architecture(three, three)


# ---------------------------------------------------------------------------
# Trainer CLI flags
# ---------------------------------------------------------------------------

def test_trainer_cli_ms_conv_flags_and_architecture_config():
    parser = trainer.build_parser()
    default = parser.parse_args([])
    assert default.ms_conv == "none"
    for mode in ("none", "3scale", "local"):
        args = parser.parse_args(["--ms-conv", mode])
        assert args.ms_conv == mode
    with pytest.raises(SystemExit):
        parser.parse_args(["--ms-conv", "invalid"])
    help_text = parser.format_help()
    assert "--ms-conv" in help_text
    assert "3scale" in help_text and "local" in help_text
    # Frozen arm CLI flags resolve to the exact expected configs/params.
    common = ["--dim", "768", "--layers", "8", "--heads", "12",
              "--seq", "512", "--causal-sdpa", "--no-checkpoint",
              "--modern-block", "--optimizer", "muon", "--muon-lr", "0.02",
              "--muon-momentum", "0.95", "--muon-ns-steps", "5",
              "--muon-wd", "0.1", "--muon-scale", "standard"]
    for extra, ff, mode, expected in (
        ([], 2048, "none", 63027047),
        (["--ms-conv", "3scale"], 2044, "3scale", 63027047),
        (["--ms-conv", "local"], 2047, "local", 63033191),
    ):
        args = parser.parse_args(common + ["--ff", str(ff)] + extra)
        model = TransformerLM(
            8192, args.dim, args.layers, args.heads, args.ff,
            max_seq=args.seq, causal_sdpa=args.causal_sdpa,
            modern_block=True, ms_conv=args.ms_conv)
        assert count_params(model) == expected
        assert model.config_dict()["ms_conv"] == mode
        assert model.config_dict()["ff"] == ff
