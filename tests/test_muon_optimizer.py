"""Tests for the opt-in Muon optimizer (src/atomzero/muon.py)."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
import torch

from atomzero.muon import (
    MuonAdamW,
    build_optimizer,
    is_muon_parameter,
    muon_update_scale,
    newton_schulz_orthogonalize,
    route_parameters,
)
from atomzero.transformer import TransformerLM

ROOT = Path(__file__).resolve().parents[1]


def _tiny_model(seed: int = 7) -> TransformerLM:
    torch.manual_seed(seed)
    return TransformerLM(64, 32, 2, 4, 64, max_seq=16)


def _load_trainer():
    spec = importlib.util.spec_from_file_location(
        "train_dense_lm_under_test",
        ROOT / "research" / "train_dense_lm.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _ref_newton_schulz(g: torch.Tensor, steps: int) -> torch.Tensor:
    a, b, c = 3.4445, -4.7750, 2.0315
    x = g.float()
    transposed = x.size(0) > x.size(1)
    if transposed:
        x = x.T
    x = x / (x.norm() + 1e-7)
    for _ in range(steps):
        mat = x @ x.T
        poly = b * mat + c * (mat @ mat)
        x = a * x + poly @ x
    if transposed:
        x = x.T
    return x


@pytest.mark.parametrize("shape", [(5, 3), (3, 5)])
@pytest.mark.parametrize("nesterov", [True, False])
def test_muon_step_matches_reference(shape, nesterov) -> None:
    torch.manual_seed(11)
    lr, momentum, ns_steps, wd = 0.1, 0.9, 3, 0.1
    initial = torch.randn(shape)
    param = initial.clone()
    opt = MuonAdamW(
        [{"params": [param], "use_muon": True, "lr": lr,
          "weight_decay": wd}],
        muon_momentum=momentum, muon_ns_steps=ns_steps,
        muon_nesterov=nesterov, muon_scale="standard")
    grads = [torch.randn(shape), torch.randn(shape)]
    expected = initial.clone()
    buf = torch.zeros(shape)
    for grad in grads:
        param.grad = grad.clone()
        opt.step()
        buf = momentum * buf + (1 - momentum) * grad
        upd = (1 - momentum) * grad + momentum * buf if nesterov else buf
        ortho = _ref_newton_schulz(upd, ns_steps)
        ortho = ortho * muon_update_scale(shape[0], shape[1], "standard")
        expected = expected * (1 - lr * wd) - lr * ortho
    assert torch.allclose(param, expected, atol=1e-5, rtol=1e-4)


def test_newton_schulz_polar_factor_and_scaling() -> None:
    torch.manual_seed(3)
    g = torch.randn(24, 12)
    q = newton_schulz_orthogonalize(g, steps=5)
    assert q.shape == g.shape
    assert torch.isfinite(q).all()
    # The 5-step quintic polynomial pushes singular values toward 1 and
    # improves conditioning relative to the raw Gaussian matrix.
    singular = torch.linalg.svdvals(q)
    assert torch.all(singular > 0.5)
    assert torch.all(singular < 1.5)
    assert torch.linalg.cond(q) < torch.linalg.cond(g)
    assert muon_update_scale(8, 4, "standard") == pytest.approx(2 ** 0.5)
    assert muon_update_scale(4, 8, "standard") == pytest.approx(1.0)
    assert muon_update_scale(8, 4, "rms") == pytest.approx(
        0.2 * 8 ** 0.5)
    with pytest.raises(ValueError):
        newton_schulz_orthogonalize(torch.randn(4), steps=5)
    with pytest.raises(ValueError):
        muon_update_scale(8, 4, "bogus")


def test_parameter_routing() -> None:
    model = _tiny_model()
    muon, adamw = route_parameters(model)
    muon_names = {name for name, _ in muon}
    adamw_names = {name for name, _ in adamw}
    assert muon_names and adamw_names
    assert not (muon_names & adamw_names)
    for name, param in muon:
        assert param.ndim == 2
        assert name.startswith("blocks.")
    for name, param in model.named_parameters():
        if param.ndim == 1:
            assert name in adamw_names
    for expected in ("tok.weight", "pos.weight", "ln.weight", "ln.bias"):
        assert expected in adamw_names
    assert "blocks.0.attn.in_proj_weight" in muon_names
    assert "blocks.0.attn.out_proj.weight" in muon_names
    assert "blocks.0.mlp.0.weight" in muon_names
    assert "blocks.0.mlp.2.weight" in muon_names
    # Embeddings and untied heads stay on AdamW even when 2D.
    assert not is_muon_parameter("embed.weight", torch.zeros(4, 3))
    assert not is_muon_parameter("head.weight", torch.zeros(4, 3))
    assert not is_muon_parameter("blocks.0.ln.weight", torch.zeros(3))

    opt = build_optimizer(model, "muon", lr=3e-4, weight_decay=0.1,
                          muon_lr=0.02, muon_momentum=0.9,
                          muon_ns_steps=3, muon_nesterov=False)
    assert isinstance(opt, MuonAdamW)
    groups = {g["use_muon"]: g for g in opt.param_groups}
    assert set(groups) == {True, False}
    assert groups[True]["lr"] == 0.02
    assert groups[False]["lr"] == 3e-4
    assert groups[True]["muon_momentum"] == 0.9
    assert groups[True]["muon_ns_steps"] == 3
    assert groups[True]["muon_nesterov"] is False
    assert sum(p.numel() for p in groups[True]["params"]) > 0
    assert sum(p.numel() for p in groups[False]["params"]) > 0


def test_default_adamw_path_unchanged() -> None:
    model_a = _tiny_model(seed=5)
    model_b = _tiny_model(seed=5)
    opt_a = build_optimizer(model_a, "adamw", lr=3e-4,
                            betas=(0.9, 0.95), weight_decay=0.1)
    opt_b = torch.optim.AdamW(model_b.parameters(), lr=3e-4,
                              betas=(0.9, 0.95), weight_decay=0.1)
    assert type(opt_a) is torch.optim.AdamW
    torch.manual_seed(13)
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
    # Default optimizer selection is AdamW.
    assert build_optimizer(_tiny_model(), "adamw").param_groups[0]["lr"] == 3e-4


def test_decoupled_weight_decay() -> None:
    # Zero gradient -> Newton-Schulz update is zero, only decoupled decay acts.
    p = torch.linspace(-1.0, 1.0, 12).reshape(4, 3)
    before = p.clone()
    opt = MuonAdamW(
        [{"params": [p], "use_muon": True, "lr": 0.1,
          "weight_decay": 0.5}],
        muon_momentum=0.9, muon_ns_steps=2)
    p.grad = torch.zeros_like(p)
    opt.step()
    assert torch.allclose(p, before * (1 - 0.1 * 0.5))
    # AdamW fallback path also applies decoupled decay on zero gradient.
    p1 = torch.linspace(-1.0, 1.0, 5)
    before1 = p1.clone()
    opt1 = MuonAdamW(
        [{"params": [p1], "use_muon": False, "lr": 0.1,
          "weight_decay": 0.5}])
    p1.grad = torch.zeros_like(p1)
    opt1.step()
    assert torch.allclose(p1, before1 * (1 - 0.1 * 0.5))


def test_missing_and_1d_parameters_handled() -> None:
    torch.manual_seed(17)
    p2 = torch.randn(4, 3)
    p1 = torch.randn(5)
    p_missing = torch.randn(2, 4)
    opt = MuonAdamW(
        [{"params": [p2, p1, p_missing], "use_muon": True, "lr": 0.05,
          "weight_decay": 0.0}],
        muon_momentum=0.9, muon_ns_steps=3)
    before_missing = p_missing.clone()
    before_p2, before_p1 = p2.clone(), p1.clone()
    p2.grad = torch.randn_like(p2)
    p1.grad = torch.randn_like(p1)
    opt.step()
    assert torch.isfinite(p2).all() and torch.isfinite(p1).all()
    assert torch.equal(p_missing, before_missing)
    assert not torch.equal(p2, before_p2)
    assert not torch.equal(p1, before_p1)
    assert "momentum_buffer" in opt.state[p2]
    assert "exp_avg" in opt.state[p1]
    assert "momentum_buffer" not in opt.state[p1]
    assert p_missing not in opt.state


def test_state_dict_roundtrip(tmp_path) -> None:
    torch.manual_seed(19)
    model_a = _tiny_model(seed=3)
    model_b = _tiny_model(seed=3)
    opt_a = build_optimizer(model_a, "muon", lr=3e-4, weight_decay=0.1,
                            muon_lr=0.02, muon_momentum=0.9,
                            muon_ns_steps=2)
    x = torch.randint(0, 64, (2, 16))
    y = torch.randint(0, 64, (2, 16))

    def step(model, opt):
        opt.zero_grad(set_to_none=True)
        logits = model(x)
        loss = torch.nn.functional.cross_entropy(
            logits.reshape(-1, logits.size(-1)), y.reshape(-1))
        loss.backward()
        opt.step()
        return float(loss.detach())

    step(model_a, opt_a)
    state = opt_a.state_dict()
    path = tmp_path / "optimizer.pt"
    torch.save(state, path)
    loaded = torch.load(path, map_location="cpu", weights_only=False)
    opt_b = build_optimizer(model_b, "muon", lr=3e-4, weight_decay=0.1,
                            muon_lr=0.02, muon_momentum=0.9,
                            muon_ns_steps=2)
    model_b.load_state_dict(model_a.state_dict())
    opt_b.load_state_dict(loaded)
    assert opt_b.param_groups[0]["use_muon"] is True
    assert opt_b.param_groups[1]["use_muon"] is False
    step(model_a, opt_a)
    step(model_b, opt_b)
    for p_a, p_b in zip(model_a.parameters(), model_b.parameters()):
        assert torch.allclose(p_a, p_b, atol=1e-6, rtol=1e-5)
    # Muon hidden params keep one momentum buffer; AdamW params keep two.
    for group in opt_b.param_groups:
        for param in group["params"]:
            st = opt_b.state[param]
            if group["use_muon"] and param.ndim == 2:
                assert "momentum_buffer" in st
                assert "exp_avg" not in st
            else:
                assert "exp_avg" in st and "exp_avg_sq" in st


@pytest.mark.parametrize("optimizer", ["adamw", "muon"])
def test_tiny_lm_step_finite(optimizer) -> None:
    model = _tiny_model(seed=23)
    opt = build_optimizer(model, optimizer, lr=3e-4, betas=(0.9, 0.95),
                          weight_decay=0.1, muon_lr=0.02,
                          muon_momentum=0.95, muon_ns_steps=3)
    torch.manual_seed(29)
    x = torch.randint(0, 64, (2, 16))
    y = torch.randint(0, 64, (2, 16))
    before = [p.detach().clone() for p in model.parameters()]
    for _ in range(2):
        opt.zero_grad(set_to_none=True)
        logits = model(x)
        loss = torch.nn.functional.cross_entropy(
            logits.reshape(-1, logits.size(-1)), y.reshape(-1))
        assert torch.isfinite(loss)
        loss.backward()
        for param in model.parameters():
            if param.grad is not None:
                assert torch.isfinite(param.grad).all()
        opt.step()
    assert torch.isfinite(loss)
    for param in model.parameters():
        assert torch.isfinite(param).all()
    assert any(not torch.equal(p.detach(), b)
               for p, b in zip(model.parameters(), before))


def test_cli_flags_and_checkpoint_metadata() -> None:
    trainer = _load_trainer()
    parser = trainer.build_parser()
    args = parser.parse_args([])
    assert args.optimizer == "adamw"
    assert args.muon_lr == 0.02
    assert args.muon_momentum == 0.95
    assert args.muon_ns_steps == 5
    assert args.muon_scale == "standard"
    assert args.muon_no_nesterov is False
    meta = trainer.optimizer_metadata(args)
    assert meta == {"optimizer_name": "adamw", "optimizer_config": None}

    muon_args = parser.parse_args([
        "--optimizer", "muon", "--muon-lr", "0.03",
        "--muon-momentum", "0.9", "--muon-ns-steps", "7",
        "--muon-wd", "0.05", "--muon-scale", "rms",
        "--muon-no-nesterov"])
    meta = trainer.optimizer_metadata(muon_args)
    assert meta["optimizer_name"] == "muon"
    assert meta["optimizer_config"] == {
        "muon_lr": 0.03, "muon_momentum": 0.9, "muon_ns_steps": 7,
        "muon_nesterov": False, "muon_wd": 0.05, "muon_scale": "rms"}

    # Old checkpoints without metadata are treated as AdamW; mismatch aborts.
    trainer.check_resume_optimizer({}, "adamw")
    trainer.check_resume_optimizer({"optimizer_name": "adamw"}, "adamw")
    trainer.check_resume_optimizer({"optimizer_name": "muon"}, "muon")
    with pytest.raises(SystemExit):
        trainer.check_resume_optimizer({"optimizer_name": "adamw"}, "muon")
    with pytest.raises(SystemExit):
        trainer.check_resume_optimizer({"optimizer_name": "muon"}, "adamw")
