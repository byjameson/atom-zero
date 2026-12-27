"""Tests for the opt-in Gated DeltaNet linear-attention hybrid LM."""
from __future__ import annotations

import pytest
import torch
import torch.nn as nn

from atomzero.gated_deltanet import (
    GatedDeltaNet,
    gated_delta_rule_chunkwise,
    gated_delta_rule_recurrent,
)
from atomzero.transformer import (
    Block,
    GatedDeltaNetBlock,
    TransformerLM,
    parse_hybrid_layers,
    resolve_layer_schedule,
)


def _random_gdn_inputs(b=2, h=3, t=19, dk=8, dv=8, seed=0):
    g = torch.Generator().manual_seed(seed)
    q = torch.randn(b, h, t, dk, generator=g)
    k = torch.randn(b, h, t, dk, generator=g)
    v = torch.randn(b, h, t, dv, generator=g)
    q = torch.nn.functional.normalize(q, dim=-1)
    k = torch.nn.functional.normalize(k, dim=-1)
    log_alpha = -torch.nn.functional.softplus(
        torch.randn(b, h, t, generator=g) * 2.0)
    beta = torch.sigmoid(torch.randn(b, h, t, generator=g))
    return q, k, v, log_alpha, beta


def _toy_hybrid(**kwargs):
    torch.manual_seed(kwargs.pop("seed", 0))
    return TransformerLM(
        64, 32, 4, 4, 64, max_seq=48, hybrid_layers="L,L,L,F",
        linear_attn_chunk_size=8, **kwargs)


@pytest.mark.parametrize("impl", ["chunk", "recurrent"])
def test_gated_deltanet_layer_is_strictly_causal(impl: str) -> None:
    torch.manual_seed(0)
    layer = GatedDeltaNet(32, 4, chunk_size=8, impl=impl).eval()
    x = torch.randn(2, 20, 32)
    x_changed = x.clone()
    x_changed[:, 12:] = torch.randn_like(x_changed[:, 12:]) * 10.0
    with torch.no_grad():
        y = layer(x)
        y_changed = layer(x_changed)
    # Outputs at positions 0..11 only see inputs up to position 11 (including
    # the causal short convolution); future perturbations must not leak back.
    torch.testing.assert_close(y[:, :12], y_changed[:, :12],
                               atol=1e-6, rtol=0.0)
    assert not torch.allclose(y[:, 12:], y_changed[:, 12:])


@pytest.mark.parametrize("impl", ["chunk", "recurrent"])
def test_hybrid_lm_is_causal(impl: str) -> None:
    model = _toy_hybrid(linear_attn_impl=impl, seed=3).eval()
    x = torch.randint(0, 64, (2, 17))
    changed = x.clone()
    changed[:, 13:] = (changed[:, 13:] + 7) % 64
    with torch.no_grad():
        y = model(x)
        y_changed = model(changed)
    torch.testing.assert_close(y[:, :13], y_changed[:, :13],
                               atol=1e-5, rtol=1e-5)
    assert not torch.allclose(y[:, 13:], y_changed[:, 13:])


def test_chunkwise_matches_recurrent_reference_and_gradients() -> None:
    q, k, v, log_alpha, beta = _random_gdn_inputs(t=19)
    for chunk_size in (1, 4, 7, 8, 64):
        o_chunk, h_chunk = gated_delta_rule_chunkwise(
            q, k, v, log_alpha, beta, chunk_size=chunk_size)
        o_rec, h_rec = gated_delta_rule_recurrent(q, k, v, log_alpha, beta)
        torch.testing.assert_close(o_chunk, o_rec, atol=1e-5, rtol=1e-5)
        torch.testing.assert_close(h_chunk, h_rec, atol=1e-5, rtol=1e-5)

    # Gradients through the chunked triangular solve must match the reference.
    target = torch.randn_like(o_chunk)
    inputs_chunk = [t.detach().clone().requires_grad_(True)
                    for t in (q, k, v, log_alpha, beta)]
    inputs_rec = [t.detach().clone().requires_grad_(True)
                  for t in (q, k, v, log_alpha, beta)]
    out_c, state_c = gated_delta_rule_chunkwise(
        *inputs_chunk, chunk_size=7)
    out_r, state_r = gated_delta_rule_recurrent(*inputs_rec)
    ((out_c * target).sum() + state_c.sum()).backward()
    ((out_r * target).sum() + state_r.sum()).backward()
    for gc, gr in zip(inputs_chunk, inputs_rec):
        torch.testing.assert_close(gc.grad, gr.grad, atol=1e-4, rtol=1e-4)


def test_chunk_and_recurrent_modules_match_end_to_end() -> None:
    chunk_model = _toy_hybrid(linear_attn_impl="chunk", seed=5).eval()
    rec_model = _toy_hybrid(linear_attn_impl="recurrent", seed=5).eval()
    rec_model.load_state_dict(chunk_model.state_dict())
    x = torch.randint(0, 64, (2, 19))
    with torch.no_grad():
        y_chunk = chunk_model(x)
        y_rec = rec_model(x)
    torch.testing.assert_close(y_chunk, y_rec, atol=1e-4, rtol=1e-4)


@pytest.mark.parametrize("impl", ["chunk", "recurrent"])
def test_gated_deltanet_gradient_flow_and_finite(impl: str) -> None:
    torch.manual_seed(0)
    layer = GatedDeltaNet(32, 4, chunk_size=8, impl=impl)
    t = 13 if impl == "chunk" else 5
    x = torch.randn(2, t, 32, requires_grad=True)
    y = layer(x)
    assert torch.isfinite(y).all()
    loss = y.pow(2).mean()
    loss.backward()
    assert x.grad is not None and torch.isfinite(x.grad).all()
    assert float(x.grad.abs().sum()) > 0.0
    expected = {
        "in_proj.weight", "conv.weight", "z_proj.weight", "out_proj.weight",
        "a_proj.weight", "b_proj.weight", "decay_bias", "beta_bias",
        "o_norm.weight",
    }
    for name, param in layer.named_parameters():
        assert param.grad is not None, f"no grad for {name}"
        assert torch.isfinite(param.grad).all(), f"non-finite grad for {name}"
        if name in expected:
            assert float(param.grad.abs().sum()) > 0.0, name


def test_gated_deltanet_no_nan_for_extreme_decay() -> None:
    torch.manual_seed(1)
    for bias_value in (-60.0, 0.0, 60.0):
        layer = GatedDeltaNet(32, 4, chunk_size=16).train()
        with torch.no_grad():
            layer.decay_bias.fill_(bias_value)
        x = torch.randn(2, 96, 32, requires_grad=True)
        y = layer(x)
        assert torch.isfinite(y).all()
        loss = y.pow(2).mean()
        loss.backward()
        assert x.grad is not None and torch.isfinite(x.grad).all()
        for param in layer.parameters():
            if param.grad is not None:
                assert torch.isfinite(param.grad).all()


def test_hybrid_schedule_and_validation() -> None:
    assert resolve_layer_schedule(8, 0.0) == ["full"] * 8
    assert resolve_layer_schedule(8, 1.0) == ["linear"] * 8
    assert resolve_layer_schedule(8, 0.75) == (
        ["linear"] * 3 + ["full"] + ["linear"] * 3 + ["full"])
    assert resolve_layer_schedule(4, 0.75) == [
        "linear", "linear", "linear", "full"]
    assert resolve_layer_schedule(4, 0.0, hybrid_layers="F,L,L,F") == [
        "full", "linear", "linear", "full"]
    assert resolve_layer_schedule(4, 0.75, hybrid_layers="FLFL") == [
        "full", "linear", "full", "linear"]
    assert parse_hybrid_layers("linear,full,linear,full", 4) == [
        "linear", "full", "linear", "full"]
    for bad_ratio in (-0.1, 1.1):
        with pytest.raises(ValueError):
            resolve_layer_schedule(4, bad_ratio)
    with pytest.raises(ValueError):
        resolve_layer_schedule(4, hybrid_layers="L,F")
    with pytest.raises(ValueError):
        resolve_layer_schedule(4, hybrid_layers="L,X,L,F")
    with pytest.raises(ValueError):
        TransformerLM(64, 32, 4, 4, 64, linear_attn_impl="unknown")


def test_hybrid_param_counts_and_block_types() -> None:
    torch.manual_seed(0)
    dim, heads, ff, vocab, max_seq, conv_k = 32, 4, 64, 64, 32, 4
    dense = TransformerLM(vocab, dim, 4, heads, ff, max_seq=max_seq)
    hybrid = TransformerLM(
        vocab, dim, 4, heads, ff, max_seq=max_seq, linear_attn_ratio=0.75,
        linear_attn_conv_kernel=conv_k)
    assert hybrid.layer_types == [
        "linear", "linear", "linear", "full"]
    for block, layer_type in zip(hybrid.blocks, hybrid.layer_types):
        assert isinstance(block, GatedDeltaNetBlock if layer_type == "linear"
                          else Block)
    assert all(isinstance(b, Block) for b in dense.blocks)

    dh = dim // heads
    # Analytic exclusive parameter delta of one GDN block over a dense block.
    delta = (dim * dim + 2 * dim * heads + 2 * heads
             + 3 * dim * (conv_k + 1) + dh - 4 * dim)
    dense_params = sum(p.numel() for p in dense.parameters())
    hybrid_params = sum(p.numel() for p in hybrid.parameters())
    assert hybrid_params == dense_params + 3 * delta

    all_linear = TransformerLM(
        vocab, dim, 4, heads, ff, max_seq=max_seq, linear_attn_ratio=1.0,
        linear_attn_conv_kernel=conv_k)
    assert all(isinstance(b, GatedDeltaNetBlock) for b in all_linear.blocks)
    assert sum(p.numel() for p in all_linear.parameters()) == (
        dense_params + 4 * delta)

    no_conv = TransformerLM(
        vocab, dim, 4, heads, ff, max_seq=max_seq, linear_attn_ratio=1.0,
        linear_attn_conv_kernel=1)
    delta_no_conv = (dim * dim + 2 * dim * heads + 2 * heads
                     + 3 * dim * 2 + dh - 4 * dim)
    assert sum(p.numel() for p in no_conv.parameters()) == (
        dense_params + 4 * delta_no_conv)


def test_default_dense_path_matches_manual_block_stack() -> None:
    vocab, dim, layers, heads, ff, max_seq = 64, 32, 2, 4, 64, 16
    torch.manual_seed(7)
    model = TransformerLM(
        vocab, dim, layers, heads, ff, max_seq=max_seq).eval()
    assert model.layer_types == ["full"] * layers
    assert all(isinstance(b, Block) for b in model.blocks)
    assert not any("conv" in k or "o_norm" in k for k in model.state_dict())
    keys = list(model.state_dict())

    # Rebuild the historical dense module sequence with identical RNG order.
    torch.manual_seed(7)
    tok = nn.Embedding(vocab, dim)
    pos = nn.Embedding(max_seq, dim)
    blocks = nn.ModuleList(
        [Block(dim, heads, ff, False) for _ in range(layers)])
    ln = nn.LayerNorm(dim)
    head = nn.Linear(dim, vocab, bias=False)
    head.weight = tok.weight
    ref = nn.Module()
    ref.tok, ref.pos, ref.blocks, ref.ln, ref.head = (
        tok, pos, blocks, ln, head)
    ref.apply(TransformerLM._init)
    assert keys == list(ref.state_dict())
    for key, value in model.state_dict().items():
        assert torch.equal(value, ref.state_dict()[key]), key

    x = torch.randint(0, vocab, (2, max_seq))
    with torch.no_grad():
        h = ref.tok(x) + ref.pos(torch.arange(max_seq))[None, :, :]
        mask = torch.triu(torch.full((max_seq, max_seq), float("-inf")),
                          diagonal=1)
        for block in ref.blocks:
            h = block(h, mask)
        expected = ref.head(ref.ln(h))
        actual = model(x)
    torch.testing.assert_close(actual, expected, atol=0, rtol=0)


def test_checkpoint_config_roundtrip_and_eval_loader(tmp_path) -> None:
    torch.manual_seed(11)
    model = TransformerLM(
        64, 32, 4, 4, 64, max_seq=32, causal_sdpa=True,
        linear_attn_ratio=0.75, linear_attn_chunk_size=8).eval()
    cfg = model.architecture_config()
    assert cfg["layer_types"] == ["linear", "linear", "linear", "full"]
    assert cfg["linear_attn_impl"] == "chunk"
    assert cfg["linear_attn_ratio"] == 0.75
    restored = TransformerLM.from_config(cfg).eval()
    restored.load_state_dict(model.state_dict())
    assert list(restored.state_dict()) == list(model.state_dict())
    assert restored.architecture_config() == cfg
    x = torch.randint(0, 64, (2, 17))
    with torch.no_grad():
        expected = model(x)
        actual = restored(x)
    torch.testing.assert_close(actual, expected, atol=0, rtol=0)

    # Explicit schedule roundtrips through the same config helper.
    torch.manual_seed(12)
    explicit = TransformerLM(
        64, 32, 4, 4, 64, max_seq=32, hybrid_layers="F,L,F,L",
        linear_attn_conv_kernel=3, linear_attn_chunk_size=5)
    cfg_explicit = explicit.architecture_config()
    restored_explicit = TransformerLM.from_config(cfg_explicit)
    restored_explicit.load_state_dict(explicit.state_dict())
    assert restored_explicit.layer_types == ["full", "linear", "full", "linear"]
    assert restored_explicit.linear_attn_conv_kernel == 3
    assert restored_explicit.linear_attn_chunk_size == 5

    # Legacy dense config without any hybrid keys still loads as dense.
    legacy_cfg = {"vocab": 64, "dim": 32, "layers": 2, "heads": 4,
                  "ff": 64, "max_seq": 16}
    torch.manual_seed(7)
    legacy = TransformerLM(64, 32, 2, 4, 64, max_seq=16)
    legacy_loaded = TransformerLM.from_config(legacy_cfg)
    legacy_loaded.load_state_dict(legacy.state_dict())
    assert legacy_loaded.layer_types == ["full", "full"]

    # eval_pretrain.load_model must reconstruct the hybrid architecture.
    from research.eval_pretrain import load_model
    ckpt_dir = tmp_path / "hybrid_ckpt"
    ckpt_dir.mkdir()
    torch.save({"config": cfg, "state": model.state_dict(),
                "step": 123, "seen": 456}, ckpt_dir / "model.pt")
    loaded, loaded_cfg, loaded_ckpt = load_model(ckpt_dir)
    loaded.eval()
    assert loaded_cfg == cfg
    assert loaded_ckpt["step"] == 123
    assert loaded.layer_types == model.layer_types
    with torch.no_grad():
        torch.testing.assert_close(loaded(x), expected, atol=0, rtol=0)
