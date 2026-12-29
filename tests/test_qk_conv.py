"""Feature tests for opt-in attention-internal causal depthwise q/k/v conv.

Covers default-off bit-identical baseline behavior (logits/state_dict/config/
RNG keys), causal layout/shape math for arbitrary T, exact 63M parameter counts
for the frozen arms plus dense baseline delta accounting, trunk RNG/init
parity, zero-init baseline equality (residual conv), gradients reaching conv
weights, Muon routing excluding 3D conv weights, checkpoint metadata,
checkpoint/from_config/resume mismatch validation, normal vs
forward_checkpointed parity, eval_pretrain strict load compatibility and a
finite tiny CPU train step.
"""
from __future__ import annotations

import copy
import hashlib
import json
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
    QK_CONV_KERNEL,
    QK_CONV_MODES,
    QK_CONV_PLACEMENT,
    CausalQKConv,
    TransformerLM,
    transformer_from_config,
)
from research import train_dense_lm as trainer

REPO = Path(__file__).resolve().parents[1]
TINY = dict(vocab=101, dim=32, layers=2, heads=2, ff=64, max_seq=16)


def tiny_model(seed: int = 7, **overrides) -> TransformerLM:
    kwargs = dict(TINY, modern_block=True, causal_sdpa=True)
    kwargs.update(overrides)
    torch.manual_seed(seed)
    return TransformerLM(**kwargs)


def count_params(model: torch.nn.Module) -> int:
    return sum(p.numel() for p in model.parameters())


def causal_reference(
    x: torch.Tensor, weights: list[torch.Tensor],
    kernel: int = QK_CONV_KERNEL,
) -> torch.Tensor:
    """Residual causal formula: out[b,t,c] = x[b,t,c] +
    sum_k w[c,0,k] * x[b, t-(K-1-k), c] (zero-padded past)."""
    b, t, d = x.shape
    out = x.clone()
    for weight in weights:
        for pos in range(t):
            for k in range(kernel):
                src = pos - (kernel - 1 - k)
                if 0 <= src < t:
                    out[:, pos, :] += x[:, src, :] * weight[:, 0, k]
    return out


def tensor_sha(t: torch.Tensor) -> str:
    return hashlib.sha256(
        t.detach().contiguous().cpu().numpy().tobytes()).hexdigest()


# ---------------------------------------------------------------------------
# Default-off bit-identical baseline
# ---------------------------------------------------------------------------

def test_default_off_is_bit_identical_and_adds_no_keys_or_config_fields():
    off = tiny_model(seed=11)
    explicit = tiny_model(seed=11, qk_conv="none")
    assert off.qk_conv == "none"
    assert off.qk_conv_kernel == QK_CONV_KERNEL == 4
    assert off.qk_conv_placement == QK_CONV_PLACEMENT
    assert QK_CONV_MODES == ("none", "qkv", "qk")
    assert QK_CONV_PLACEMENT == "after_qkv_projection_before_rope_qk_norm"
    assert list(off.state_dict().keys()) == list(explicit.state_dict().keys())
    assert not any("qk_conv" in k for k in off.state_dict())
    assert all(getattr(block, "qk_conv", None) is None
               for block in off.blocks)
    assert all(block.qk_conv_mode == "none" for block in off.blocks)
    # Default-off config is exactly the pre-feature baseline config: no
    # qk_conv* keys are serialized and the dict matches explicit none.
    cfg = off.config_dict()
    assert not any("qk_conv" in k for k in cfg)
    assert cfg == explicit.config_dict()
    assert json.dumps(cfg, sort_keys=True) == json.dumps(
        explicit.config_dict(), sort_keys=True)
    x = torch.randint(0, TINY["vocab"], (2, 12),
                      generator=torch.Generator().manual_seed(1))
    off.eval()
    explicit.eval()
    with torch.no_grad():
        a = off(x)
        b = explicit(x)
    assert torch.equal(a, b)
    # Construction with explicit none consumes identical RNG and weights.
    torch.manual_seed(99)
    m1 = TransformerLM(**TINY, modern_block=True, causal_sdpa=True)
    s1 = torch.get_rng_state().clone()
    torch.manual_seed(99)
    m2 = TransformerLM(**TINY, modern_block=True, causal_sdpa=True,
                       qk_conv="none")
    s2 = torch.get_rng_state().clone()
    assert torch.equal(s1, s2)
    for k, v in m1.state_dict().items():
        assert torch.equal(v, m2.state_dict()[k]), k


def test_invalid_qk_conv_mode_rejected():
    with pytest.raises(ValueError):
        TransformerLM(**TINY, modern_block=True, causal_sdpa=True,
                      qk_conv="bogus")
    with pytest.raises(ValueError):
        TransformerLM(**TINY, modern_block=True, causal_sdpa=True,
                      qk_conv=None)
    with pytest.raises(ValueError):
        TransformerLM(**TINY, modern_block=True, causal_sdpa=True,
                      qk_conv=1)
    with pytest.raises(ValueError):
        CausalQKConv(8, "none")
    with pytest.raises(ValueError):
        CausalQKConv(8, "qkv", kernel_size=5)
    with pytest.raises(ValueError):
        CausalQKConv(0, "qkv")


def test_forbidden_qk_conv_combinations_fail_closed():
    common = dict(TINY, modern_block=True, causal_sdpa=True)
    # Missing modern block / modern flags.
    with pytest.raises(ValueError):
        TransformerLM(**TINY, causal_sdpa=True, qk_conv="qkv")
    with pytest.raises(ValueError):
        TransformerLM(vocab=101, dim=32, layers=2, heads=2, ff=64,
                      max_seq=16, causal_sdpa=True, rope=True, rmsnorm=True,
                      swiglu=True, qk_norm=True, value_residual=True,
                      gated_attn=False, qk_conv="qkv")
    # Non-causal attention rejected.
    with pytest.raises(ValueError):
        TransformerLM(**TINY, modern_block=True, causal_sdpa=False,
                      qk_conv="qkv")
    # Hybrid / GDN flags rejected.
    with pytest.raises(ValueError):
        TransformerLM(**common, linear_attn_ratio=0.5, qk_conv="qkv")
    with pytest.raises(ValueError):
        TransformerLM(**common, hybrid_layers="L,L", qk_conv="qk")
    with pytest.raises(ValueError):
        TransformerLM(**TINY, modern_block=False, causal_sdpa=True,
                      modern_deltanet=True, qk_conv="qkv")
    # TTT memory rejected.
    with pytest.raises(ValueError):
        TransformerLM(**common, ttt_layers="0", qk_conv="qkv")
    with pytest.raises(ValueError):
        TransformerLM(**common, memory_module="ttt", qk_conv="qk")
    # Speedrun flags rejected.
    with pytest.raises(ValueError):
        TransformerLM(**common, speedrun_tricks=True, qk_conv="qkv")
    for flag in ("smear_gate", "unet_skips", "bigram_hash"):
        with pytest.raises(ValueError):
            TransformerLM(**common, **{flag: True}, qk_conv="qk")


# ---------------------------------------------------------------------------
# Layout, causal padding, arbitrary T, no future leakage
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("mode", ["qkv", "qk"])
def test_causal_qk_conv_matches_causal_reference_shape_and_values(mode):
    torch.manual_seed(3)
    conv = CausalQKConv(5, mode)
    assert conv.dim == 5
    assert conv.mode == mode
    assert conv.q_conv.weight.shape == (5, 1, 4)
    assert conv.k_conv.weight.shape == (5, 1, 4)
    assert conv.q_conv.bias is None and conv.k_conv.bias is None
    if mode == "qkv":
        assert conv.v_conv is not None
        assert conv.v_conv.weight.shape == (5, 1, 4)
        assert conv.v_conv.bias is None
    else:
        assert conv.v_conv is None
    weights_q, weights_k, weights_v = [], [], []
    with torch.no_grad():
        for module, bucket in ((conv.q_conv, weights_q),
                               (conv.k_conv, weights_k),
                               (getattr(conv, "v_conv", None), weights_v)):
            if module is None:
                continue
            assert torch.count_nonzero(module.weight) == 0
            module.weight.normal_(0, 0.3)
            bucket.append(module.weight.detach().clone())
    v_input = None
    for t in (1, 2, 3, 4, 5, 9, 17):
        q = torch.randn(2, t, 5)
        k = torch.randn(2, t, 5)
        v = torch.randn(2, t, 5)
        v_input = v
        qc, kc, vc = conv(q, k, v)
        assert qc.shape == kc.shape == vc.shape == (2, t, 5)
        assert torch.allclose(qc, causal_reference(q, weights_q),
                              atol=1e-6, rtol=1e-6)
        assert torch.allclose(kc, causal_reference(k, weights_k),
                              atol=1e-6, rtol=1e-6)
        if mode == "qkv":
            assert torch.allclose(vc, causal_reference(v, weights_v),
                                  atol=1e-6, rtol=1e-6)
        else:
            assert torch.equal(vc, v_input)


@pytest.mark.parametrize("mode", ["qkv", "qk"])
def test_causal_qk_conv_causality_future_and_kernel_boundary(mode):
    torch.manual_seed(5)
    conv = CausalQKConv(3, mode)
    with torch.no_grad():
        for module in (conv.q_conv, conv.k_conv, conv.v_conv):
            if module is not None:
                module.weight.copy_(torch.tensor(
                    [1.0, 2.0, 3.0, 4.0]).view(1, 1, 4).repeat(3, 1, 1))
    q = torch.randn(1, 20, 3)
    k = torch.randn(1, 20, 3)
    v = torch.randn(1, 20, 3)
    qc, kc, vc = conv(q, k, v)
    q2, k2, v2 = q.clone(), k.clone(), v.clone()
    q2[:, 14:] = torch.randn_like(q2[:, 14:])
    k2[:, 14:] = torch.randn_like(k2[:, 14:])
    v2[:, 14:] = torch.randn_like(v2[:, 14:])
    qc2, kc2, vc2 = conv(q2, k2, v2)
    # Future tokens cannot affect q/k/v outputs at positions <= 13.
    assert torch.equal(qc[:, :14], qc2[:, :14])
    assert torch.equal(kc[:, :14], kc2[:, :14])
    assert torch.equal(vc[:, :14], vc2[:, :14])
    if mode == "qkv":
        assert not torch.equal(vc[:, 14:], vc2[:, 14:])
    else:
        # qk mode leaves v unchanged (no v conv tensor).
        assert torch.equal(vc, v)
        assert torch.equal(vc2, v2)
    # Impulse response at position 13 only sees 13,12,11,10 (kernel 4 lag 3).
    for src, should_affect in ((10, True), (11, True), (12, True),
                               (13, True), (9, False), (14, False)):
        z = torch.zeros(1, 20, 3)
        z[:, src, :] = 1.0
        out_q, out_k, out_v = conv(z, z, z)
        changed = bool(out_q[:, 13, :].abs().max() > 0)
        assert changed is should_affect, (src, should_affect, mode)
    # Weight orientation: newest token (t=13) multiplies last tap w[..., 3].
    w = conv.q_conv.weight.detach()
    assert torch.allclose(
        qc[:, 13, :],
        q[:, 13, :] + q[:, 13, :] * w[:, 0, 3] + q[:, 12, :] * w[:, 0, 2]
        + q[:, 11, :] * w[:, 0, 1] + q[:, 10, :] * w[:, 0, 0],
        atol=1e-6)
    # Model-level causality: future tokens leave earlier logits exact.
    model = tiny_model(seed=13, qk_conv=mode)
    with torch.no_grad():
        for block in model.blocks:
            for c in (block.qk_conv.q_conv, block.qk_conv.k_conv,
                      block.qk_conv.v_conv):
                if c is not None:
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


def test_causal_qk_conv_rejects_bad_layout():
    conv = CausalQKConv(4, "qkv")
    with pytest.raises(ValueError):
        conv(torch.randn(4, 8), torch.randn(4, 8), torch.randn(4, 8))
    with pytest.raises(ValueError):
        conv(torch.randn(1, 4, 5), torch.randn(1, 4, 4),
             torch.randn(1, 4, 4))
    with pytest.raises(ValueError):
        conv(torch.randn(1, 4, 4), torch.randn(1, 4, 4),
             torch.randn(1, 4, 5))
    # Empty sequence works as identity.
    z = torch.randn(2, 0, 4)
    q, k, v = conv(z, z, z)
    assert q.shape == (2, 0, 4)


# ---------------------------------------------------------------------------
# Exact parameter counts, zero-init, RNG/init parity, step-0 logits
# ---------------------------------------------------------------------------

def test_exact_63m_parameter_counts_for_frozen_arms():
    common = dict(vocab=8192, dim=768, layers=8, heads=12, max_seq=512,
                  causal_sdpa=True, modern_block=True)
    dense = TransformerLM(ff=3072, vocab=8192, dim=768, layers=8, heads=12,
                          max_seq=512, causal_sdpa=True)
    control = TransformerLM(ff=2048, **common)
    qkv = TransformerLM(ff=2044, qk_conv="qkv", **common)
    qk = TransformerLM(ff=2045, qk_conv="qk", **common)
    assert count_params(dense) == 63389184
    assert count_params(control) == 63027047
    assert count_params(qkv) == 63027047
    assert count_params(qk) == 63020903
    assert count_params(control) - count_params(dense) == -362137
    assert count_params(qkv) - count_params(dense) == -362137
    assert count_params(qk) - count_params(dense) == -368281
    assert count_params(qkv) - count_params(control) == 0
    assert count_params(qk) - count_params(control) == -6144
    # Conv contribution math: per-layer 768*4 per conv tensor.
    conv_qkv = [p for n, p in qkv.named_parameters() if ".qk_conv." in n]
    conv_qk = [p for n, p in qk.named_parameters() if ".qk_conv." in n]
    assert len(conv_qkv) == 8 * 3
    assert len(conv_qk) == 8 * 2
    assert all(p.ndim == 3 and tuple(p.shape) == (768, 1, 4)
               for p in conv_qkv + conv_qk)
    assert sum(p.numel() for p in conv_qkv) == 73728
    assert sum(p.numel() for p in conv_qk) == 49152
    assert all(torch.count_nonzero(p) == 0 for p in conv_qkv + conv_qk)
    # No v conv tensor for qk.
    assert not any(".v_conv." in n for n, _ in qk.named_parameters())
    assert qkv.config_dict()["qk_conv"] == "qkv"
    assert qkv.config_dict()["qk_conv_kernel"] == 4
    assert qkv.config_dict()["qk_conv_placement"] == QK_CONV_PLACEMENT
    assert qk.config_dict()["qk_conv"] == "qk"
    assert not any("qk_conv" in k for k in control.config_dict())
    # Capacity deltas: qkv exact match (0), qk -6144 (-0.009748%).
    qk_delta_pct = 100.0 * (count_params(qk) - count_params(control)) \
        / count_params(control)
    assert abs(qk_delta_pct - (-0.009748)) < 1e-5
    assert abs(qk_delta_pct) < 0.5


@pytest.mark.parametrize("mode", ["qkv", "qk"])
def test_zero_init_conv_does_not_shift_trunk_rng_and_step0_logits_equal(mode):
    control = tiny_model(seed=123, ff=48)
    candidate = tiny_model(seed=123, ff=48, qk_conv=mode)
    cand_sd = candidate.state_dict()
    ctrl_sd = control.state_dict()
    conv_keys = [k for k in cand_sd if "qk_conv" in k]
    per_layer = 3 if mode == "qkv" else 2
    assert len(conv_keys) == TINY["layers"] * per_layer
    assert all(cand_sd[k].ndim == 3 and tuple(cand_sd[k].shape) ==
               (TINY["dim"], 1, 4) for k in conv_keys)
    assert all(torch.count_nonzero(cand_sd[k]) == 0 for k in conv_keys)
    assert [k for k in cand_sd if k not in conv_keys] == list(ctrl_sd.keys())
    for key, value in ctrl_sd.items():
        assert torch.equal(value, cand_sd[key]), key
        assert tensor_sha(value) == tensor_sha(cand_sd[key]), key
    assert tensor_sha(control.tok.weight) == tensor_sha(candidate.tok.weight)
    assert candidate.qk_conv == mode
    assert candidate.blocks[0].qk_conv is not None
    assert control.blocks[0].qk_conv is None
    # Step-0 logits exactly equal (zero conv residual contribution).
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
    conv = CausalQKConv(32, "qkv")
    after = torch.get_rng_state()
    assert torch.equal(before, after)
    assert all(torch.count_nonzero(p) == 0 for p in conv.parameters())
    conv2 = CausalQKConv(32, "qk")
    assert torch.equal(before, torch.get_rng_state())
    assert all(torch.count_nonzero(p) == 0 for p in conv2.parameters())


# ---------------------------------------------------------------------------
# Gradients, Muon routing, tiny train step
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("mode", ["qkv", "qk"])
def test_gradients_reach_conv_weights_after_step1_and_train_step_finite(mode):
    model = tiny_model(seed=21, qk_conv=mode)
    conv_params = [(n, p) for n, p in model.named_parameters()
                   if "qk_conv" in n]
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
    control = tiny_model(seed=31, ff=48)
    qkv = tiny_model(seed=31, ff=48, qk_conv="qkv")
    qk = tiny_model(seed=31, ff=48, qk_conv="qk")
    mu_c, ad_c = route_parameters(control)
    mu_v, ad_v = route_parameters(qkv)
    mu_k, ad_k = route_parameters(qk)
    assert (len(mu_c), len(mu_v), len(mu_k)) == (len(mu_c),) * 3
    assert sum(p.numel() for _, p in mu_c) == sum(
        p.numel() for _, p in mu_v) == sum(p.numel() for _, p in mu_k)
    assert all(p.ndim == 2 for _, p in mu_v + mu_k)
    assert not any("qk_conv" in n for n, _ in mu_v + mu_k)
    conv_v = {n for n, _ in ad_v if "qk_conv" in n}
    conv_k = {n for n, _ in ad_k if "qk_conv" in n}
    assert len(conv_v) == TINY["layers"] * 3
    assert len(conv_k) == TINY["layers"] * 2
    assert len(ad_v) - len(ad_c) == TINY["layers"] * 3
    assert len(ad_k) - len(ad_c) == TINY["layers"] * 2
    assert all(p.ndim == 3 for n, p in qkv.named_parameters()
               if "qk_conv" in n)
    for name, param in qkv.named_parameters():
        if "qk_conv" in name:
            assert not is_muon_parameter(name, param)
            assert not is_muon_parameter(
                name, param.detach().reshape(-1)[:4])
    # build_optimizer puts conv params in the non-Muon group only.
    opt = build_optimizer(qkv, "muon", muon_lr=0.02, lr=6e-4)
    assert len(opt.param_groups) == 2
    muon_ids = {id(p) for g in opt.param_groups if g.get("use_muon")
                for p in g["params"]}
    adam_ids = {id(p) for g in opt.param_groups if not g.get("use_muon")
                for p in g["params"]}
    conv_ids = {id(p) for n, p in qkv.named_parameters()
                if "qk_conv" in n}
    assert conv_ids <= adam_ids
    assert not (conv_ids & muon_ids)
    assert len(muon_ids) == len(mu_v)
    assert len(adam_ids) == len(ad_v)
    # One Muon optimizer step succeeds (3D weights never hit Newton-Schulz).
    ids_in = torch.randint(0, TINY["vocab"], (2, 8),
                           generator=torch.Generator().manual_seed(4))
    targets = torch.randint(0, TINY["vocab"], (2, 8),
                            generator=torch.Generator().manual_seed(5))
    logits = qkv(ids_in)
    loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)),
                           targets.reshape(-1))
    loss.backward()
    opt.step()
    assert torch.isfinite(loss)
    assert all(torch.isfinite(p).all() for p in qkv.parameters())
    with pytest.raises(ValueError):
        newton_schulz_orthogonalize(torch.randn(4, 1, 2))


# ---------------------------------------------------------------------------
# forward_checkpointed parity
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("mode", ["qkv", "qk"])
def test_forward_checkpointed_parity_logits_and_grads(mode):
    model = tiny_model(seed=41, qk_conv=mode)
    with torch.no_grad():
        for block in model.blocks:
            for c in (block.qk_conv.q_conv, block.qk_conv.k_conv,
                      block.qk_conv.v_conv):
                if c is not None:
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
        assert torch.allclose(
            model(ids_in), trainer.forward_checkpointed(ref_model, ids_in),
            atol=1e-6, rtol=1e-6)


def test_forward_checkpointed_legacy_dense_path_unchanged():
    model = tiny_model(seed=51, modern_block=False)
    assert model.qk_conv == "none"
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

@pytest.mark.parametrize("mode", ["none", "qkv", "qk"])
def test_checkpoint_save_load_from_config_roundtrip(tmp_path, mode):
    model = tiny_model(seed=61, qk_conv=mode)
    if mode != "none":
        with torch.no_grad():
            for block in model.blocks:
                for c in (block.qk_conv.q_conv, block.qk_conv.k_conv,
                          block.qk_conv.v_conv):
                    if c is not None:
                        c.weight.normal_(0, 0.1)
    cfg = model.config_dict()
    if mode == "none":
        assert not any("qk_conv" in k for k in cfg)
    else:
        assert cfg["qk_conv"] == mode
        assert cfg["qk_conv_kernel"] == 4
        assert cfg["qk_conv_placement"] == QK_CONV_PLACEMENT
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
        assert not any("qk_conv" in k for k in rebuilt.state_dict())
    else:
        assert any("qk_conv" in k for k in rebuilt.state_dict())
    # eval_pretrain.load_model uses transformer_from_config and strict load.
    from research import eval_pretrain
    ckpt_dir = tmp_path / "ckptdir"
    ckpt_dir.mkdir()
    torch.save({"config": cfg, "state": model.state_dict(), "step": 1,
                "seen": 10}, ckpt_dir / "model.pt")
    loaded_model, loaded_cfg, _ck = eval_pretrain.load_model(ckpt_dir)
    loaded_model.eval()
    assert loaded_cfg == cfg
    assert transformer_from_config(cfg).config_dict() == cfg
    with torch.no_grad():
        assert torch.equal(model(x), loaded_model(x))


def test_legacy_config_without_qk_conv_keys_and_from_config_validation():
    cfg = tiny_model(seed=71).config_dict()
    assert not any("qk_conv" in k for k in cfg)
    legacy = TransformerLM.from_config(cfg)
    assert legacy.qk_conv == "none"
    assert legacy.qk_conv_kernel == 4
    assert legacy.qk_conv_placement == QK_CONV_PLACEMENT
    assert not any("qk_conv" in k for k in legacy.state_dict())
    assert legacy.config_dict() == cfg
    good = tiny_model(seed=72, qk_conv="qkv").config_dict()
    assert good["qk_conv"] == "qkv"
    bad = copy.deepcopy(good)
    bad["qk_conv"] = "bogus"
    with pytest.raises(ValueError):
        TransformerLM.from_config(bad)
    bad = copy.deepcopy(good)
    bad["qk_conv_kernel"] = 5
    with pytest.raises(ValueError):
        TransformerLM.from_config(bad)
    bad = copy.deepcopy(good)
    bad["qk_conv_kernel"] = True
    with pytest.raises(ValueError):
        TransformerLM.from_config(bad)
    bad = copy.deepcopy(good)
    bad["qk_conv_placement"] = "post_rope"
    with pytest.raises(ValueError):
        TransformerLM.from_config(bad)
    bad = copy.deepcopy(good)
    bad["qk_conv"] = None
    with pytest.raises(ValueError):
        TransformerLM.from_config(bad)
    # Enabled mode cannot be rebuilt without modern flags/causal SDPA.
    bad = copy.deepcopy(good)
    bad["modern_block"] = False
    bad["rope"] = False
    with pytest.raises(ValueError):
        TransformerLM.from_config(bad)
    bad = copy.deepcopy(good)
    bad["causal_sdpa"] = False
    with pytest.raises(ValueError):
        TransformerLM.from_config(bad)


def test_architecture_mismatch_and_resume_validation_for_qk_conv():
    control = tiny_model(seed=81).config_dict()
    qkv = tiny_model(seed=81, qk_conv="qkv").config_dict()
    qk = tiny_model(seed=81, qk_conv="qk").config_dict()
    assert trainer.architecture_mismatch(control, control) == []
    assert trainer.architecture_mismatch(qkv, qkv) == []
    assert trainer.architecture_mismatch(qk, qk) == []
    assert "qk_conv" in trainer.architecture_mismatch(control, qkv)
    assert "qk_conv" in trainer.architecture_mismatch(control, qk)
    assert "qk_conv" in trainer.architecture_mismatch(qkv, qk)
    bad = copy.deepcopy(qkv)
    bad["qk_conv_kernel"] = 5
    assert "qk_conv_kernel" in trainer.architecture_mismatch(qkv, bad)
    bad = copy.deepcopy(qkv)
    bad["qk_conv_placement"] = "post_rope"
    assert "qk_conv_placement" in trainer.architecture_mismatch(qkv, bad)
    # Legacy saved checkpoint (keys absent) is compatible with none, not on.
    legacy = copy.deepcopy(control)
    for key in ("qk_conv", "qk_conv_kernel", "qk_conv_placement"):
        legacy.pop(key, None)
    assert trainer.architecture_mismatch(legacy, control) == []
    assert "qk_conv" in trainer.architecture_mismatch(legacy, qkv)
    assert "qk_conv" in trainer.architecture_mismatch(legacy, qk)
    with pytest.raises(SystemExit) as exc:
        trainer.check_resume_architecture(control, qkv)
    assert "qk_conv" in str(exc.value)
    trainer.check_resume_architecture(qkv, qkv)
    trainer.check_resume_architecture(qk, qk)


def test_checkpoint_metadata_helpers_exact_and_fail_closed():
    control = tiny_model(seed=91)
    qkv = tiny_model(seed=91, qk_conv="qkv")
    qk = tiny_model(seed=91, qk_conv="qk")
    assert trainer.qk_conv_checkpoint_metadata(control) is None
    mv = trainer.qk_conv_checkpoint_metadata(qkv)
    mk = trainer.qk_conv_checkpoint_metadata(qk)
    assert mv == {
        "mode": "qkv", "kernel": 4, "placement": QK_CONV_PLACEMENT,
        "params": TINY["layers"] * 3 * TINY["dim"] * 4,
        "layers": TINY["layers"], "dim": TINY["dim"],
    }
    assert mk["mode"] == "qk"
    assert mk["params"] == TINY["layers"] * 2 * TINY["dim"] * 4
    ctrl_ck = {"config": control.config_dict()}
    assert trainer.qk_conv_checkpoint_problems(ctrl_ck, control.config_dict()) == []
    # Stray enabled metadata on default-off checkpoint rejected.
    bad = dict(ctrl_ck)
    bad["qk_conv"] = mv
    assert trainer.qk_conv_checkpoint_problems(bad, control.config_dict())
    qkv_ck = {"config": qkv.config_dict(), "qk_conv": mv}
    assert trainer.qk_conv_checkpoint_problems(qkv_ck, qkv.config_dict()) == []
    # Missing metadata rejected for enabled checkpoint.
    assert trainer.qk_conv_checkpoint_problems(
        {"config": qkv.config_dict()}, qkv.config_dict())
    bad = {"config": qkv.config_dict(), "qk_conv": dict(mv, params=1)}
    probs = trainer.qk_conv_checkpoint_problems(bad, qkv.config_dict())
    assert any("qk_conv.params" in p for p in probs)
    bad = {"config": qkv.config_dict(),
           "qk_conv": dict(mv, placement="post_rope")}
    assert any("qk_conv.placement" in p for p in
               trainer.qk_conv_checkpoint_problems(bad, qkv.config_dict()))
    bad = {"config": qkv.config_dict(), "qk_conv": dict(mv, extra=1)}
    assert any("unexpected keys" in p for p in
               trainer.qk_conv_checkpoint_problems(bad, qkv.config_dict()))


# ---------------------------------------------------------------------------
# Trainer CLI flags
# ---------------------------------------------------------------------------

def test_trainer_cli_qk_conv_flags_and_architecture_config():
    parser = trainer.build_parser()
    default = parser.parse_args([])
    assert default.qk_conv == "none"
    for mode in ("none", "qkv", "qk"):
        args = parser.parse_args(["--qk-conv", mode])
        assert args.qk_conv == mode
    with pytest.raises(SystemExit):
        parser.parse_args(["--qk-conv", "invalid"])
    help_text = parser.format_help()
    assert "--qk-conv" in help_text
    assert "qkv" in help_text and "qk" in help_text
    # Frozen arm CLI flags resolve to the exact expected configs/params.
    common = ["--dim", "768", "--layers", "8", "--heads", "12",
              "--seq", "512", "--causal-sdpa", "--no-checkpoint",
              "--modern-block", "--optimizer", "muon", "--muon-lr", "0.02",
              "--muon-momentum", "0.95", "--muon-ns-steps", "5",
              "--muon-wd", "0.1", "--muon-scale", "standard"]
    for extra, ff, mode, expected in (
        (["--qk-conv", "none"], 2048, "none", 63027047),
        (["--qk-conv", "qkv"], 2044, "qkv", 63027047),
        (["--qk-conv", "qk"], 2045, "qk", 63020903),
    ):
        args = parser.parse_args(common + ["--ff", str(ff)] + extra)
        assert args.qk_conv == mode
        model = TransformerLM(
            8192, args.dim, args.layers, args.heads, args.ff,
            max_seq=args.seq, causal_sdpa=args.causal_sdpa,
            modern_block=args.modern_block, qk_conv=args.qk_conv)
        assert count_params(model) == expected
        assert model.config_dict()["ff"] == ff
        if mode == "none":
            assert not any("qk_conv" in k for k in model.config_dict())
        else:
            assert model.config_dict()["qk_conv"] == mode
            assert model.config_dict()["qk_conv_kernel"] == 4
            assert model.config_dict()["qk_conv_placement"] == QK_CONV_PLACEMENT


def test_trainer_main_rejects_forbidden_qk_conv_cli_combos_fail_closed(
        monkeypatch):
    base = ["train_dense_lm.py", "--qk-conv", "qkv",
            "--modern-block", "--causal-sdpa"]
    cases = [
        base + ["--linear-attn-ratio", "0.5"],
        base + ["--hybrid-layers", "L,L"],
        base + ["--modern-deltanet"],
        base + ["--arch", "modern-deltanet"],
        base + ["--memory-module", "ttt"],
        base + ["--ttt-layers", "0"],
        base + ["--ttt-every", "2"],
        base + ["--ttt-no-learnable-init"],
        base + ["--speedrun-tricks"],
        base + ["--smear-gate"],
        base + ["--unet-skips"],
        base + ["--bigram-hash"],
        ["train_dense_lm.py", "--qk-conv", "qkv", "--causal-sdpa"],
        ["train_dense_lm.py", "--qk-conv", "qkv", "--modern-block"],
        ["train_dense_lm.py", "--qk-conv", "qk", "--modern-block"],
    ]
    for argv in cases:
        monkeypatch.setattr(sys, "argv", argv)
        with pytest.raises(SystemExit) as exc:
            trainer.main()
        msg = str(exc.value)
        assert "--qk-conv" in msg or "requires" in msg, (argv, msg)
