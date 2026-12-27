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
