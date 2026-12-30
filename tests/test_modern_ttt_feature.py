"""Contract and sanity tests for the opt-in TTT / fast-weight memory layer."""
from __future__ import annotations

import json
import sys

import pytest
import torch
import torch.nn.functional as F

from atomzero.transformer import TransformerLM
from atomzero.ttt_memory import (
    TTTLinearMemory,
    normalize_ttt_spec,
    resolve_ttt_layers,
)


def _dense_keys(layers: int) -> set[str]:
    keys = {"tok.weight", "pos.weight", "ln.weight", "ln.bias", "head.weight"}
    for i in range(layers):
        p = f"blocks.{i}."
        keys |= {
            p + "ln1.weight", p + "ln1.bias",
            p + "attn.in_proj_weight", p + "attn.in_proj_bias",
            p + "attn.out_proj.weight", p + "attn.out_proj.bias",
            p + "ln2.weight", p + "ln2.bias",
            p + "mlp.0.weight", p + "mlp.0.bias",
            p + "mlp.2.weight", p + "mlp.2.bias",
        }
    return keys


def test_default_dense_path_unchanged():
    torch.manual_seed(11)
    model = TransformerLM(64, 32, 2, 4, 64, max_seq=16)
    assert set(model.state_dict()) == _dense_keys(2)
    assert not any("ttt" in key for key in model.state_dict())
    assert model.ttt_config == {"enabled": False}
    assert all(getattr(block, "ttt", None) is None for block in model.blocks)

    # Explicitly passing the disabled selectors keeps the identical dense path.
    torch.manual_seed(11)
    model2 = TransformerLM(
        64, 32, 2, 4, 64, max_seq=16, ttt_layers="", ttt_every=0,
        ttt_mode="replace_ffn")
    assert list(model.state_dict()) == list(model2.state_dict())
    model2.load_state_dict(model.state_dict())
    x = torch.randint(0, 64, (2, 16))
    with torch.no_grad():
        assert torch.equal(model(x), model2(x))


def test_layer_spec_resolution_and_validation():
    assert resolve_ttt_layers("all", 4) == [0, 1, 2, 3]
    assert resolve_ttt_layers("none", 4) == []
    assert resolve_ttt_layers("", 4) == []
    assert resolve_ttt_layers("0,2,4-5", 6) == [0, 2, 4, 5]
    assert resolve_ttt_layers(None, 5, every=2) == [0, 2, 4]
    assert resolve_ttt_layers([3, 1, 3], 4) == [1, 3]
    assert normalize_ttt_spec([1, 3], 4) == "1,3"
    with pytest.raises(ValueError):
        resolve_ttt_layers("0", 4, every=2)
    with pytest.raises(ValueError):
        resolve_ttt_layers("4", 4)
    with pytest.raises(ValueError):
        resolve_ttt_layers(None, 4, every=-1)
    with pytest.raises(ValueError):
        TransformerLM(64, 32, 2, 4, 64, max_seq=8, ttt_layers="all",
                      ttt_mode="bogus")
    with pytest.raises(ValueError):
        TransformerLM(64, 32, 2, 4, 64, max_seq=8, ttt_layers="all",
                      ttt_heads=5)
    alias_model = TransformerLM(64, 32, 2, 4, 64, max_seq=8,
                                memory_module="ttt")
    assert alias_model.ttt_config["layers"] == [0, 1]
    assert alias_model.ttt_config["mode"] == "residual"


def test_layer_shape_parameter_count_and_no_init_state():
    dim, heads = 32, 4
    head_dim = dim // heads
    layer = TTTLinearMemory(dim, heads, chunk_size=4, learnable_init=True)
    expected = (4 * dim * dim + dim * dim + 4 * dim + dim * heads + heads
                + dim + heads * head_dim * head_dim)
    assert sum(p.numel() for p in layer.parameters()) == expected
    x = torch.randn(2, 11, dim)
    out, state = layer.forward_with_state(x)
    assert out.shape == x.shape
    assert state.shape == (2, heads, head_dim, head_dim)
    assert torch.isfinite(out).all()
    with pytest.raises(ValueError):
        layer(torch.randn(2, 5, dim + 1))

    no_init = TTTLinearMemory(dim, heads, chunk_size=4, learnable_init=False)
    expected_no_init = expected - heads * head_dim * head_dim
    assert sum(p.numel() for p in no_init.parameters()) == expected_no_init
    assert "init_state" not in dict(no_init.named_parameters())
    _, state0 = no_init.forward_with_state(x)
    assert torch.isfinite(state0).all()


def test_chunked_scan_matches_sequential_delta_rule():
    """The UT/chunk form must equal the explicit per-token recurrence."""
    torch.manual_seed(5)
    dim, heads, t = 16, 2, 7
    chunk = 3
    layer = TTTLinearMemory(dim, heads, chunk_size=chunk).double()
    x = torch.randn(2, t, dim, dtype=torch.float64)
    out, final_state = layer.forward_with_state(x)

    h = layer.in_norm(x)
    q = F.normalize(layer.q_proj(h).view(2, t, heads, dim // heads),
                    p=2, dim=-1, eps=layer.eps)
    k = F.normalize(layer.k_proj(h).view(2, t, heads, dim // heads),
                    p=2, dim=-1, eps=layer.eps)
    v = layer.v_proj(h).view(2, t, heads, dim // heads)
    beta = torch.sigmoid(layer.beta_proj(h))
    gate = torch.sigmoid(layer.gate_proj(h))
    state = layer.init_state.double().unsqueeze(0).expand(2, -1, -1, -1).clone()
    q, k, v = q.transpose(1, 2), k.transpose(1, 2), v.transpose(1, 2)
    beta = beta.transpose(1, 2)
    ref = torch.empty(2, heads, t, dim // heads, dtype=torch.float64)
    for i in range(t):
        ki = k[:, :, i, :]
        vi = v[:, :, i, :]
        bi = beta[:, :, i].unsqueeze(-1)
        pred = torch.matmul(ki.unsqueeze(-2), state).squeeze(-2)
        state = state + bi.unsqueeze(-1) * torch.matmul(
            ki.unsqueeze(-1), (vi - pred).unsqueeze(-2))
        ref[:, :, i, :] = torch.matmul(
            q[:, :, i, :].unsqueeze(-2), state).squeeze(-2)
    ref = ref.transpose(1, 2).contiguous().view(2, t, dim)
    ref = layer.out_proj(layer.out_norm(ref) * gate)
    assert torch.allclose(out, ref, atol=1e-9, rtol=1e-7)
    assert torch.allclose(final_state, state, atol=1e-9, rtol=1e-7)


@pytest.mark.parametrize("mode", ["residual", "replace_ffn"])
def test_strict_causality_full_model_and_layer(mode):
    torch.manual_seed(17)
    model = TransformerLM(
        64, 32, 2, 4, 64, max_seq=16, ttt_layers="all",
        ttt_mode=mode, ttt_chunk=4).eval()
    x = torch.randint(0, 64, (2, 16))
    x_future = x.clone()
    x_future[:, 9:] = (x_future[:, 9:] + 7) % 64
    with torch.no_grad():
        y1 = model(x)
        y2 = model(x_future)
    assert torch.allclose(y1[:, :9], y2[:, :9], atol=1e-5, rtol=1e-5)
    assert not torch.allclose(y1[:, 9:], y2[:, 9:], atol=1e-4, rtol=1e-4)

    layer = TTTLinearMemory(32, 4, chunk_size=4).eval()
    h = torch.randn(2, 10, 32)
    h_future = h.clone()
    h_future[:, 6:] = 2.0 * h_future[:, 6:] + 1.5 * torch.randn(
        2, 4, 32, generator=torch.Generator().manual_seed(19))
    with torch.no_grad():
        o1 = layer(h)
        o2 = layer(h_future)
    assert torch.allclose(o1[:, :6], o2[:, :6], atol=1e-5, rtol=1e-5)
    assert not torch.allclose(o1[:, 6:], o2[:, 6:], atol=1e-4, rtol=1e-4)


def test_gradient_flow_and_finite_outer_gradients():
    torch.manual_seed(23)
    model = TransformerLM(
        64, 32, 2, 4, 64, max_seq=16, ttt_layers="all",
        ttt_mode="residual", ttt_chunk=4)
    x = torch.randint(0, 64, (2, 16))
    logits = model(x)
    assert torch.isfinite(logits).all()
    loss = torch.nn.functional.cross_entropy(
        logits.reshape(-1, 64), torch.randint(0, 64, (32,)))
    loss.backward()
    ttt_params = [(n, p) for block in model.blocks
                  for n, p in block.ttt.named_parameters()]
    assert ttt_params
    for name, param in ttt_params:
        assert param.grad is not None, name
        assert torch.isfinite(param.grad).all(), name
        assert param.grad.abs().sum() > 0, name
    for name, param in model.named_parameters():
        if param.grad is not None:
            assert torch.isfinite(param.grad).all(), name
    # Non-TTT outer parameters also receive gradient through the memory path.
    assert model.tok.weight.grad is not None
    assert model.tok.weight.grad.abs().sum() > 0


def test_fast_weights_adapt_within_sequence():
    torch.manual_seed(31)
    layer = TTTLinearMemory(32, 4, chunk_size=8).eval()
    x = torch.randn(2, 16, 32)
    with torch.no_grad():
        init_state = layer._initial_state(2, x.device, torch.float32)
        out_short, state_short = layer.forward_with_state(x[:, :8])
        out_long, state_long = layer.forward_with_state(x)
        noise = torch.randn(x.shape, generator=torch.Generator().manual_seed(33))
        out_other, state_other = layer.forward_with_state(x + noise)
    assert init_state.abs().max() == 0
    assert state_short.abs().max() > 1e-4
    assert state_long.abs().max() > 1e-4
    assert not torch.allclose(state_short, state_long, atol=1e-5)
    assert not torch.allclose(state_long, state_other, atol=1e-4)
    # Same token at position 0 is context-free, but at a later position the
    # adapted fast weight changes its output.
    probe = torch.randn(2, 1, 32)
    with torch.no_grad():
        fresh = layer(probe)
        prefix = torch.randn(2, 12, 32)
        seq = torch.cat([prefix, probe], dim=1)
        adapted = layer(seq)[:, -1:]
    assert not torch.allclose(fresh, adapted, atol=1e-4)


def test_checkpoint_roundtrip_and_from_config(tmp_path):
    torch.manual_seed(41)
    config = {
        "vocab": 64, "dim": 32, "layers": 2, "heads": 4, "ff": 64,
        "max_seq": 16, "causal_sdpa": False,
    }
    model = TransformerLM(config["vocab"], config["dim"], config["layers"],
                          config["heads"], config["ff"],
                          max_seq=config["max_seq"], ttt_every=2,
                          ttt_chunk=4, ttt_mode="residual",
                          causal_sdpa=False)
    cfg = dict(config, ttt=model.ttt_config)
    assert cfg["ttt"]["enabled"] is True
    assert cfg["ttt"]["layers"] == [0]
    path = tmp_path / "model.pt"
    torch.save({"config": cfg, "state": model.state_dict()}, path)
    loaded = torch.load(path, map_location="cpu", weights_only=False)
    restored = TransformerLM.from_config(loaded["config"])
    restored.load_state_dict(loaded["state"])
    assert restored.ttt_config == model.ttt_config
    assert list(restored.state_dict()) == list(model.state_dict())
    x = torch.randint(0, 64, (2, 16))
    model.eval()
    restored.eval()
    with torch.no_grad():
        assert torch.allclose(model(x), restored(x), atol=1e-6, rtol=1e-5)

    dense_cfg = dict(config)
    dense = TransformerLM.from_config(dense_cfg)
    assert dense.ttt_config == {"enabled": False}
    assert set(dense.state_dict()) == _dense_keys(2)


def test_trainer_cli_flag_helpers():
    from types import SimpleNamespace

    from research import train_dense_lm as trainer

    base = dict(
        memory_module="none", ttt_layers="", ttt_every=0,
        ttt_mode="residual", ttt_chunk=32, ttt_heads=0, ttt_eps=1e-6,
        ttt_no_learnable_init=False, heads=8,
    )
    assert trainer._ttt_kwargs(SimpleNamespace(**base)) == {}

    kwargs = trainer._ttt_kwargs(SimpleNamespace(**{**base, "memory_module": "ttt"}))
    assert kwargs["ttt_layers"] == "all"
    assert kwargs["ttt_heads"] == 8

    kwargs = trainer._ttt_kwargs(SimpleNamespace(**{
        **base, "ttt_layers": "0,2-3", "ttt_mode": "replace_ffn",
        "ttt_chunk": 16, "ttt_heads": 4, "ttt_no_learnable_init": True,
    }))
    assert kwargs["ttt_layers"] == "0,2-3"
    assert kwargs["ttt_mode"] == "replace_ffn"
    assert kwargs["ttt_chunk"] == 16
    assert kwargs["ttt_heads"] == 4
    assert kwargs["ttt_learnable_init"] is False

    kwargs = trainer._ttt_kwargs(SimpleNamespace(**{**base, "ttt_every": 2}))
    assert kwargs["ttt_every"] == 2

    dense_cfg = {"vocab": 64, "dim": 32, "layers": 2, "heads": 4, "ff": 64}
    assert trainer._ttt_config_from_checkpoint(dense_cfg, 4) == {
        "enabled": False}
    ttt_cfg = dict(dense_cfg, ttt={
        "enabled": True, "layers": [1, 0], "mode": "residual",
        "chunk": 8, "heads": 4, "eps": 1e-6, "learnable_init": True})
    assert trainer._ttt_config_from_checkpoint(ttt_cfg, 4) == {
        "enabled": True, "layers": [0, 1], "mode": "residual",
        "chunk": 8, "heads": 4, "eps": 1e-6, "learnable_init": True}


def test_eval_loaders_support_ttt_checkpoint(tmp_path, monkeypatch, capsys):
    from research import eval_dense, eval_pretrain

    torch.manual_seed(43)
    cfg = {
        "vocab": 64, "dim": 32, "layers": 2, "heads": 4, "ff": 64,
        "max_seq": 16,
    }
    model = TransformerLM(
        64, 32, 2, 4, 64, max_seq=16, ttt_layers="all", ttt_chunk=4,
        ttt_mode="replace_ffn")
    payload = {"config": dict(cfg, ttt=model.ttt_config),
               "state": model.state_dict(), "step": 2, "seen": 64}
    out_dir = tmp_path / "ckpt"
    out_dir.mkdir()
    torch.save(payload, out_dir / "model.pt")

    loaded, loaded_cfg, ckpt = eval_pretrain.load_model(out_dir)
    assert loaded.ttt_config == model.ttt_config
    assert loaded_cfg["ttt"]["enabled"] is True
    assert ckpt["step"] == 2
    assert sum(p.numel() for p in loaded.parameters()) == sum(
        p.numel() for p in model.parameters())
    loaded.load_state_dict(model.state_dict())
    loaded.eval()
    model.eval()
    x = torch.randint(0, 64, (1, 16))
    with torch.no_grad():
        assert torch.allclose(loaded(x), model(x), atol=1e-6, rtol=1e-5)

    # eval_dense main() should reconstruct and score a TTT checkpoint too.
    import numpy as np
    corpus = tmp_path / "tokens.bin"
    rng = np.random.default_rng(7)
    rng.integers(0, 64, size=20_000, dtype=np.uint16).tofile(corpus)
    monkeypatch.setattr(sys, "argv", [
        "eval_dense.py", "--checkpoint", str(out_dir / "model.pt"),
        "--corpus", str(corpus), "--chunks", "1",
    ])
    assert eval_dense.main() == 0
    report = json.loads(capsys.readouterr().out)
    assert report["chunks"] == 1
    assert report["val_loss"] > 0


# ---------------------------------------------------------------------------
# Frozen-arm architecture/parity tests for the Modern+Muon + TTT package
# ---------------------------------------------------------------------------

BASE_COMMIT = "c0cb77b25613469218684a82861445c48198a8c4"
EXPECTED_PARAMS = {
    "control": 63027047,
    "ttt_2l": 63022463,
    "ttt_4l": 63017879,
}
DENSE_BASELINE = 63389184


def _full_kwargs(ff: int = 2048) -> dict:
    return dict(vocab=8192, dim=768, layers=8, heads=12, ff=ff,
                max_seq=512, causal_sdpa=True, modern_block=True)


def _legacy_transformer_module(tmp_path):
    import importlib.util
    import subprocess
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    raw = subprocess.run(
        ["git", "-C", str(root), "show",
         f"{BASE_COMMIT}:src/atomzero/transformer.py"],
        check=True, capture_output=True)
    path = tmp_path / "legacy_transformer_base.py"
    path.write_bytes(raw.stdout)
    spec = importlib.util.spec_from_file_location(
        "legacy_transformer_base_under_test", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_default_off_bit_identical_vs_base_commit(tmp_path):
    legacy_mod = _legacy_transformer_module(tmp_path)
    kwargs = dict(vocab=64, dim=64, layers=2, heads=4, ff=128,
                  max_seq=16, causal_sdpa=True, modern_block=True)
    torch.manual_seed(77)
    legacy = legacy_mod.TransformerLM(**kwargs).eval()
    torch.manual_seed(77)
    current = TransformerLM(**kwargs).eval()
    assert list(current.state_dict()) == list(legacy.state_dict())
    assert current.config_dict() == legacy.config_dict()
    for key, val in legacy.state_dict().items():
        assert torch.equal(current.state_dict()[key], val), key
    x = torch.randint(0, 64, (2, 16),
                      generator=torch.Generator().manual_seed(3))
    with torch.no_grad():
        assert torch.equal(current(x), legacy(x))
    torch.manual_seed(77)
    explicit = TransformerLM(ttt_layers="", ttt_every=0, ttt_mode="residual",
                             **kwargs).eval()
    assert list(explicit.state_dict()) == list(legacy.state_dict())
    assert explicit.config_dict() == legacy.config_dict()


def test_exact_arm_params_capacity_and_config_dict():
    control = TransformerLM(**_full_kwargs(2048))
    assert sum(p.numel() for p in control.parameters()) == (
        EXPECTED_PARAMS["control"])
    assert control.config_dict()["ttt"] == {"enabled": False}
    assert control.config_dict()["depth_mix"] == "none"
    assert not any(".ttt." in k for k in control.state_dict())
    del control

    t2 = TransformerLM(
        **_full_kwargs(1721), memory_module="ttt", ttt_layers="0,4",
        ttt_mode="residual", ttt_chunk=32, ttt_heads=12)
    assert sum(p.numel() for p in t2.parameters()) == EXPECTED_PARAMS["ttt_2l"]
    assert t2.config_dict()["ttt"] == {
        "enabled": True, "layers": [0, 4], "mode": "residual", "chunk": 32,
        "heads": 12, "eps": 1e-6, "learnable_init": True}
    assert [i for i, b in enumerate(t2.blocks) if b.ttt is not None] == [0, 4]
    ttt_params = sum(p.numel() for m in t2.modules()
                     if m.__class__.__name__ == "TTTLinearMemory"
                     for p in m.parameters())
    assert ttt_params == 2 * 3011340
    del t2

    t4 = TransformerLM(
        **_full_kwargs(1394), memory_module="ttt", ttt_every=2,
        ttt_mode="residual", ttt_chunk=32, ttt_heads=12)
    assert sum(p.numel() for p in t4.parameters()) == EXPECTED_PARAMS["ttt_4l"]
    assert t4.config_dict()["ttt"]["layers"] == [0, 2, 4, 6]
    assert [i for i, b in enumerate(t4.blocks) if b.ttt is not None] == [
        0, 2, 4, 6]
    ttt_params = sum(p.numel() for m in t4.modules()
                     if m.__class__.__name__ == "TTTLinearMemory"
                     for p in m.parameters())
    assert ttt_params == 4 * 3011340
    del t4

    for name in ("control", "ttt_2l", "ttt_4l"):
        pct = (EXPECTED_PARAMS[name] - DENSE_BASELINE) / DENSE_BASELINE * 100.0
        assert abs(pct) <= 1.0
    # Delta within the TTT candidate vs control for ff capacity match.
    assert EXPECTED_PARAMS["ttt_2l"] - EXPECTED_PARAMS["control"] == -4584
    assert EXPECTED_PARAMS["ttt_4l"] - EXPECTED_PARAMS["control"] == -9168
    assert 2048 - 1721 == 327 and 2048 - 1394 == 654


def test_same_geometry_trunk_init_and_rng_parity_tiny_and_full():
    # Tiny: same seed/geometry control vs TTT must have identical trunk
    # tensors and identical post-construction RNG state.
    kwargs = dict(vocab=64, dim=64, layers=3, heads=4, ff=128,
                  max_seq=16, causal_sdpa=True, modern_block=True)
    for arm_kwargs in (
            dict(memory_module="ttt", ttt_layers="0,2", ttt_mode="residual",
                 ttt_chunk=4, ttt_heads=4),
            dict(memory_module="ttt", ttt_every=2, ttt_mode="residual",
                 ttt_chunk=4, ttt_heads=4)):
        torch.manual_seed(99)
        control = TransformerLM(**kwargs)
        rng_c = torch.get_rng_state().clone()
        torch.manual_seed(99)
        ttt = TransformerLM(**kwargs, **arm_kwargs)
        rng_t = torch.get_rng_state().clone()
        assert torch.equal(rng_c, rng_t)
        cs = control.state_dict(); ts = ttt.state_dict()
        assert set(cs) < set(ts)
        for key, val in cs.items():
            assert torch.equal(ts[key], val), key
        assert all(".ttt." in k for k in set(ts) - set(cs))
        # TTT biases reset to -2.0 and init_state stays zero.
        for block in ttt.blocks:
            if block.ttt is not None:
                assert torch.all(block.ttt.beta_proj.bias == -2.0)
                assert torch.all(block.ttt.gate_proj.bias == -2.0)
                assert torch.all(block.ttt.init_state == 0.0)
        del control, ttt

    # 63M same-geometry parity at ff=2048 (control vs TTT arms using ff=2048
    # purely for parity; the frozen arms use ff=1721/1394).
    torch.manual_seed(12345)
    control = TransformerLM(**_full_kwargs(2048))
    rng_c = torch.get_rng_state().clone()
    del control
    for arm_kwargs in (
            dict(memory_module="ttt", ttt_layers="0,4",
                 ttt_mode="residual", ttt_chunk=32, ttt_heads=12),
            dict(memory_module="ttt", ttt_every=2,
                 ttt_mode="residual", ttt_chunk=32, ttt_heads=12)):
        torch.manual_seed(12345)
        control = TransformerLM(**_full_kwargs(2048))
        torch.manual_seed(12345)
        ttt = TransformerLM(**_full_kwargs(2048), **arm_kwargs)
        assert torch.equal(rng_c, torch.get_rng_state())
        cs = control.state_dict(); ts = ttt.state_dict()
        for key, val in cs.items():
            assert key in ts and torch.equal(ts[key], val), key
        del control, ttt


def test_muon_routing_ttt_and_control():
    from atomzero.muon import route_parameters
    torch.manual_seed(1)
    control = TransformerLM(**_full_kwargs(2048))
    mu, ad = route_parameters(control)
    assert sum(p.numel() for _, p in mu) == 56696832
    assert sum(p.numel() for _, p in ad) == 6330215
    assert sum(p.numel() for _, p in mu) + sum(
        p.numel() for _, p in ad) == EXPECTED_PARAMS["control"]
    del control
    t2 = TransformerLM(**_full_kwargs(1721), memory_module="ttt",
                       ttt_layers="0,4", ttt_mode="residual", ttt_chunk=32,
                       ttt_heads=12)
    mu, ad = route_parameters(t2)
    assert sum(p.numel() for _, p in mu) + sum(
        p.numel() for _, p in ad) == EXPECTED_PARAMS["ttt_2l"]
    mu_ttt = [n for n, _ in mu if ".ttt." in n]
    ad_ttt = [n for n, _ in ad if ".ttt." in n]
    assert len(mu_ttt) == 12  # 6 2D weights per TTT layer x 2 layers
    assert len(ad_ttt) == 14  # 7 non-2D params per TTT layer x 2 layers
    for n in mu_ttt:
        assert n.endswith((".q_proj.weight", ".k_proj.weight",
                           ".v_proj.weight", ".beta_proj.weight",
                           ".gate_proj.weight", ".out_proj.weight"))
    for n in ad_ttt:
        assert n.endswith((".init_state", ".in_norm.weight",
                           ".in_norm.bias", ".beta_proj.bias",
                           ".gate_proj.bias", ".out_norm.weight",
                           ".out_norm.bias"))
    del t2


def test_checkpoint_roundtrip_ttt_arms_and_resume_mismatch(tmp_path):
    from research import train_dense_lm as trainer
    t2 = TransformerLM(**_full_kwargs(1721), memory_module="ttt",
                       ttt_layers="0,4", ttt_mode="residual", ttt_chunk=32,
                       ttt_heads=12)
    cfg = t2.config_dict()
    path = tmp_path / "model.pt"
    torch.save({"config": cfg, "state": t2.state_dict()}, path)
    restored = TransformerLM.from_config(cfg)
    restored.load_state_dict(t2.state_dict(), strict=True)
    assert restored.config_dict() == cfg
    assert sum(p.numel() for p in restored.parameters()) == (
        EXPECTED_PARAMS["ttt_2l"])
    # Resume/architecture validation rejects TTT config mismatch via the
    # dedicated TTT config check (and geometry mismatch via architecture).
    t4 = TransformerLM(**_full_kwargs(1394), memory_module="ttt",
                       ttt_every=2, ttt_mode="residual", ttt_chunk=32,
                       ttt_heads=12)
    mismatch = trainer.architecture_mismatch(cfg, t4.config_dict())
    assert "ff" in mismatch
    assert trainer._ttt_config_from_checkpoint(
        cfg, 12) != trainer._ttt_config_from_checkpoint(t4.config_dict(), 12)
    assert cfg["ttt"] != t4.config_dict()["ttt"]
    # TTT on linear hybrid layers is rejected fail-closed.
    with pytest.raises(ValueError):
        TransformerLM(64, 64, 4, 4, 128, max_seq=16, causal_sdpa=True,
                      modern_block=True, hybrid_layers="LFLF",
                      memory_module="ttt", ttt_layers="0",
                      ttt_mode="residual", ttt_chunk=8, ttt_heads=4)
    del t2, t4, restored


def test_trainer_cli_ttt_flags_exact_frozen_arms():
    from research.train_dense_lm import _ttt_kwargs, build_parser
    parser = build_parser()
    base = ["--dim", "768", "--layers", "8", "--heads", "12",
            "--seq", "512", "--batch", "32", "--grad-accum", "8",
            "--steps", "3052", "--lr", "0.0006", "--warmup", "16",
            "--seed", "20270401", "--log-every", "20",
            "--save-every", "500", "--val-every", "100",
            "--causal-sdpa", "--no-checkpoint", "--modern-block",
            "--optimizer", "muon", "--muon-lr", "0.02",
            "--muon-momentum", "0.95", "--muon-ns-steps", "5",
            "--muon-wd", "0.1", "--muon-scale", "standard"]
    a0 = parser.parse_args(base + ["--ff", "2048"])
    assert _ttt_kwargs(a0) == {}
    a2 = parser.parse_args(
        base + ["--ff", "1721", "--memory-module", "ttt",
                "--ttt-layers", "0,4", "--ttt-mode", "residual",
                "--ttt-chunk", "32", "--ttt-heads", "12"])
    kw2 = _ttt_kwargs(a2)
    assert kw2 == {"ttt_layers": "0,4", "ttt_every": 0,
                   "ttt_mode": "residual", "ttt_chunk": 32,
                   "ttt_heads": 12, "ttt_eps": 1e-6,
                   "ttt_learnable_init": True}
    m2 = TransformerLM(**_full_kwargs(1721), **kw2)
    assert sum(p.numel() for p in m2.parameters()) == EXPECTED_PARAMS["ttt_2l"]
    assert m2.config_dict()["ttt"]["layers"] == [0, 4]
    a4 = parser.parse_args(
        base + ["--ff", "1394", "--memory-module", "ttt",
                "--ttt-every", "2", "--ttt-mode", "residual",
                "--ttt-chunk", "32", "--ttt-heads", "12"])
    kw4 = _ttt_kwargs(a4)
    assert kw4["ttt_layers"] is None and kw4["ttt_every"] == 2
    m4 = TransformerLM(**_full_kwargs(1394), **kw4)
    assert sum(p.numel() for p in m4.parameters()) == EXPECTED_PARAMS["ttt_4l"]
    assert m4.config_dict()["ttt"]["layers"] == [0, 2, 4, 6]
    del m2, m4
