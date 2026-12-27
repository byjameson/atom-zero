"""CPU contract tests for the proposed Applied Round15 OLR-JEPA redesign.

These tests exercise the core objective/model changes only (no data/tokenizer
load, no GPU, no frozen E11 scoring): outcome-latent definition, same-step
outcome loss, cross-step latent rollout, config/param guards, collation and
save/attach helpers.  See docs/JEPA_POSTMORTEM_AND_REDESIGN.md.
"""
from pathlib import Path
import copy
import sys

import pytest
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import jepa_applied_round15_skill_fallback as r15  # noqa: E402
import jepa_applied_round1_skill_fallback as fb  # noqa: E402


def _args(model="rolejepa_final", seed=35, extra=None):
    argv = ["--model", model, "--seed", str(seed)]
    if extra:
        argv += list(extra)
    return r15.build_parser().parse_args(argv)


def _model(seed=35, model="rolejepa_final"):
    torch.manual_seed(seed)
    cfg = r15.config_from_args(_args(model, seed))
    return r15.round15_build_model(model, cfg), cfg


def _synthetic_batch(lens, steps=3, seed=0, dim=128):
    g = torch.Generator().manual_seed(seed)
    batch = len(lens)
    prompt_ids = torch.randint(3, 100, (batch, 4), generator=g)
    prompt_mask = torch.ones(batch, 4)
    step_ids = torch.randint(3, 100, (batch, steps, 3), generator=g)
    step_mask = torch.zeros(batch, steps, 3)
    result_ids = torch.randint(3, 100, (batch, steps, 2), generator=g)
    result_mask = torch.ones(batch, steps, 2)
    lengths = torch.tensor(lens, dtype=torch.long)
    for b, L in enumerate(lens):
        for t in range(steps):
            if t < L:
                step_mask[b, t, :] = 1.0
            else:
                step_mask[b, t, 0] = 1.0
    outcome = torch.randn(batch, steps, dim, generator=g)
    return {
        "prompt_ids": prompt_ids,
        "prompt_mask": prompt_mask,
        "step_ids": step_ids,
        "step_mask": step_mask,
        "result_ids": result_ids,
        "result_mask": result_mask,
        "lengths": lengths,
        "outcome_latents": outcome,
    }


def test_round15_constants_and_fresh_protocol_guards():
    assert r15.ROUND15_ROUND == 15
    assert r15.ROUND15_SEEDS == (35, 36, 37, 38, 39)
    assert r15.ROUND15_E11_SPLIT_VERSION == "skills_v24_applied_round15_eval_v1"
    assert r15.ROUND15_E11_SPLIT_SEED == 20261234
    assert r15.ROUND15_JEPA_TARGET == "outcome_rollout"
    assert r15.ROUND15_JEPA_WEIGHT == 2.0
    assert r15.ROUND15_SIGREG_WEIGHT == 0.1
    assert r15.ROUND15_ROLLOUT_WEIGHT == 1.0
    assert r15.ROUND15_MAX_ROLLOUT_HORIZON == 4
    assert r15.ROUND15_PREDICTOR_PARAMS == 65920
    assert r15.ROUND15_ROLLOUT_PARAMS == 65920
    assert r15.ROUND15_ROLE_EMBED_PARAMS == 6 * 128
    assert r15.ROUND15_PARAMS == 1858560
    assert r15.ROUND15_JEPA_PREDICTOR_RESIDUAL is False


def test_round15_config_guards_and_controls():
    for model in fb.MODELS:
        cfg = r15.config_from_args(_args(model, 35))
        assert cfg["jepa_target"] == "outcome_rollout"
        assert cfg["jepa_weight"] == 2.0
        assert cfg["jepa_rollout_weight"] == 1.0
        assert cfg["sigreg_weight"] == 0.1
        assert cfg["steps"] == 32000
        assert not cfg.get("jepa_predictor_residual", False)
    with pytest.raises(SystemExit):
        r15.config_from_args(_args("rolejepa_final", 34))
    with pytest.raises(SystemExit):
        r15.config_from_args(_args("rolejepa_final", 40))
    with pytest.raises(SystemExit):
        r15.config_from_args(_args("rolejepa_final", 35, ["--jepa-target", "teacher"]))
    with pytest.raises(SystemExit):
        r15.config_from_args(_args("rolejepa_final", 35, ["--jepa-weight", "3.0"]))
    with pytest.raises(SystemExit):
        r15.config_from_args(_args("rolejepa_final", 35, ["--jepa-rollout-weight", "0.5"]))
    with pytest.raises(SystemExit):
        r15.config_from_args(_args("rolejepa_final", 35, ["--sigreg-weight", "0.2"]))
    with pytest.raises(SystemExit):
        r15.config_from_args(_args("rolejepa_final", 35, ["--jepa-predictor-residual"]))


def test_round15_model_params_and_structure():
    model, cfg = _model()
    total = sum(p.numel() for p in model.parameters())
    assert total == 1858560
    assert model.jepa_target_mode == "outcome_rollout"
    assert sum(p.numel() for p in model.jepa_predictor.parameters()) == 65920
    assert sum(p.numel() for p in model.jepa_rollout.parameters()) == 65920
    assert sum(p.numel() for p in model.jepa_role_embed.parameters()) == 768
    assert tuple(model.jepa_role_embed.weight.shape) == (6, 128)
    assert torch.count_nonzero(model.jepa_role_embed.weight) == 0
    assert isinstance(model.jepa_predictor, torch.nn.Sequential)
    assert isinstance(model.jepa_rollout, torch.nn.Sequential)
    assert len(model.jepa_predictor) == 3 and len(model.jepa_rollout) == 3
    assert isinstance(model.jepa_predictor[1], torch.nn.GELU)
    assert isinstance(model.jepa_rollout[1], torch.nn.GELU)
    for control, want in (("rolece_final", 1725952),
                          ("rolece_dense", 1725952),
                          ("tokenlm", 1330304)):
        cm, _ = _model(35, control)
        assert sum(p.numel() for p in cm.parameters()) == want
    bad = dict(cfg, jepa_predictor_residual=True)
    with pytest.raises((ValueError, AssertionError)):
        r15.round15_build_model("rolejepa_final", bad)
    with pytest.raises((ValueError, AssertionError)):
        r15.round15_build_model(
            "rolejepa_final", dict(cfg, jepa_target="teacher"))


def test_step_outcome_latent_is_decoder_first_query_state():
    model, _ = _model(seed=35, model="rolece_dense")
    torch.manual_seed(4)
    h = torch.randn(2, 3, 128)
    u = r15.step_outcome_latents(model, h)
    assert tuple(u.shape) == (2, 3, 128)
    # Manual formula: dec_ln(h + dec_cell([h, tok(BOS)]))
    h_flat = h.reshape(6, 128)
    bos = torch.full((6,), int(fb.BOS_ID), dtype=torch.long)
    emb = model.encoder.tok(bos)
    manual = model.dec_ln(
        h_flat + model.dec_cell(torch.cat([h_flat, emb], dim=-1)))
    assert torch.allclose(u, manual.reshape(2, 3, 128), atol=1e-6)
    # It must match position 0 of decode_logits under tied readout.
    target_ids = torch.randint(3, 50, (2, 3))
    logits = model.decode_logits(h[:, 1], target_ids)
    first_state = u[:, 1]
    assert torch.allclose(
        logits[:, 0], model.readout_logits(first_state), atol=1e-5)


def test_loss_matches_manual_formula_multistep_rollout_and_date():
    model, _ = _model(seed=35, model="rolejepa_final")
    model.eval()
    batch = _synthetic_batch([1, 2, 3], steps=3, seed=11)
    batch["outcome_latents"].requires_grad_(True)
    total, parts = r15.round15_compute_loss(
        model, batch, torch.device("cpu"), use_latent=True)
    # Manual reference implementation.
    h_seq = model.rollout(
        batch["prompt_ids"], batch["prompt_mask"],
        batch["step_ids"], batch["step_mask"])
    lengths = batch["lengths"]
    valid = (torch.arange(3).unsqueeze(0) < lengths.unsqueeze(1))
    target = batch["outcome_latents"].detach()
    rows = torch.arange(3)
    last = lengths - 1
    logits = model.decode_logits(h_seq[rows, last], batch["result_ids"][rows, last])
    mask = batch["result_mask"][rows, last] > 0.5
    ce = F.cross_entropy(logits[mask], batch["result_ids"][rows, last][mask])
    h_valid = h_seq[valid]
    pos = torch.arange(3).unsqueeze(0)
    final_mask = valid & (pos == (lengths - 1).unsqueeze(1))
    role_ids = torch.where(
        final_mask[valid], torch.ones(h_valid.shape[0], dtype=torch.long),
        torch.zeros(h_valid.shape[0], dtype=torch.long))
    pred_same = model.jepa_predictor(
        h_valid + model.jepa_role_embed(role_ids))
    l_same = F.mse_loss(pred_same, target[valid])
    # Rollout pairs for lengths [1,2,3]: (0,1) row1/row2, (0,2) row2 via two
    # rollout applications, (1,2) row2 via one.
    r_emb = model.jepa_role_embed
    r_mlp = model.jepa_rollout
    row1 = 1
    row2 = 2
    z01_r1 = r_mlp(h_seq[row1, 0] + r_emb(torch.tensor(2)))
    z01_r2 = r_mlp(h_seq[row2, 0] + r_emb(torch.tensor(2)))
    z02_r2 = r_mlp(z01_r2 + r_emb(torch.tensor(3)))
    z12_r2 = r_mlp(h_seq[row2, 1] + r_emb(torch.tensor(2)))
    errs = [
        ((z01_r1 - target[row1, 1]) ** 2).sum(),
        ((z01_r2 - target[row2, 1]) ** 2).sum(),
        ((z02_r2 - target[row2, 2]) ** 2).sum(),
        ((z12_r2 - target[row2, 2]) ** 2).sum(),
    ]
    l_roll = sum(errs) / float(4 * 128)
    jepa = l_same + 1.0 * l_roll
    sig = fb.sigreg(h_valid)
    expected_total = ce + 2.0 * jepa + 0.1 * sig
    assert torch.allclose(total, expected_total, atol=1e-5)
    assert parts["ce"] == pytest.approx(float(ce.detach()), abs=1e-5)
    assert parts["jepa_same"] == pytest.approx(float(l_same.detach()), abs=1e-5)
    assert parts["jepa_rollout"] == pytest.approx(float(l_roll.detach()), abs=1e-5)
    assert parts["jepa"] == pytest.approx(parts["jepa_same"] + parts["jepa_rollout"], abs=1e-6)
    # Targets are stop-gradient; predictors and student states get gradients.
    model.zero_grad()
    total.backward()
    assert batch["outcome_latents"].grad is None
    assert model.jepa_predictor[0].weight.grad is not None
    assert float(model.jepa_predictor[0].weight.grad.abs().sum()) > 0
    assert model.jepa_rollout[0].weight.grad is not None
    assert float(model.jepa_rollout[0].weight.grad.abs().sum()) > 0
    assert model.jepa_role_embed.weight.grad is not None
    assert float(model.jepa_role_embed.weight.grad.abs().sum()) > 0


def test_date_single_step_has_no_rollout_and_is_padded_invariant():
    model, _ = _model(seed=35, model="rolejepa_final")
    model.eval()
    batch = _synthetic_batch([1, 1], steps=2, seed=12)
    total, parts = r15.round15_compute_loss(
        model, batch, torch.device("cpu"), use_latent=True)
    assert parts["jepa_rollout"] == 0.0
    assert parts["jepa"] == pytest.approx(parts["jepa_same"], abs=1e-7)
    # Changing step-1 target latents of length-1 rows cannot change the loss.
    changed = copy.deepcopy(batch)
    changed["outcome_latents"][:, 1] += 100.0
    total2, parts2 = r15.round15_compute_loss(
        model, changed, torch.device("cpu"), use_latent=True)
    assert torch.allclose(total, total2, atol=1e-6)
    # Direct helper padding invariance: masked steps and padded targets ignored.
    h = torch.randn(2, 3, 128)
    tgt = torch.randn(2, 3, 128)
    valid = torch.tensor([[True, False, False], [True, True, False]])
    loss1 = r15._rollout_outcome_loss(model, h, tgt, valid)
    h2, tgt2 = h.clone(), tgt.clone()
    h2[0, 1:] = 999.0
    h2[1, 2] = 999.0
    tgt2[0, 1:] = 999.0
    tgt2[1, 2] = 999.0
    loss2 = r15._rollout_outcome_loss(model, h2, tgt2, valid)
    assert torch.allclose(loss1, loss2, atol=1e-6)


def test_loss_requires_outcome_latents_and_matching_mode_dim():
    model, _ = _model(seed=35, model="rolejepa_final")
    batch = _synthetic_batch([2, 2], steps=2, seed=13)
    no_target = dict(batch)
    del no_target["outcome_latents"]
    with pytest.raises(RuntimeError):
        r15.round15_compute_loss(
            model, no_target, torch.device("cpu"), use_latent=True)
    bad_dim = dict(batch)
    bad_dim["outcome_latents"] = torch.randn(2, 2, 64)
    with pytest.raises(RuntimeError):
        r15.round15_compute_loss(
            model, bad_dim, torch.device("cpu"), use_latent=True)
    model.jepa_target_mode = "teacher"
    with pytest.raises(RuntimeError):
        r15.round15_compute_loss(
            model, batch, torch.device("cpu"), use_latent=True)
    # Controls (use_latent=False) need no outcome latents and ignore mode.
    control, _ = _model(seed=35, model="rolece_final")
    total, parts = r15.round15_compute_loss(
        control, no_target, torch.device("cpu"), use_latent=False)
    assert "jepa" not in parts
    assert torch.isfinite(total)


def test_round15_collate_adds_padded_outcome_latents():
    examples = []
    for idx, n_steps in enumerate((2, 1)):
        ex = {
            "id": f"ex-{idx}",
            "skill": "arith" if n_steps == 2 else "date",
            "prompt_ids": [3, 4],
            "step_masked_ids": [[5, 6]] * n_steps,
            "step_gold_ids": [[5, 6]] * n_steps,
            "step_result_ids": [[7, 2]] * n_steps,
            "step_result_values": [0] * n_steps,
            "outcome_latent": torch.full((n_steps, 128), float(idx + 1)),
        }
        examples.append(ex)
    batch = r15.round15_collate_executor(examples)
    assert tuple(batch["outcome_latents"].shape) == (2, 2, 128)
    assert torch.all(batch["outcome_latents"][0, :2] == 1.0)
    assert torch.all(batch["outcome_latents"][0, 2:] == 0.0)
    assert torch.all(batch["outcome_latents"][1, 0] == 2.0)
    assert torch.all(batch["outcome_latents"][1, 1:] == 0.0)
    no_outcome = [{k: v for k, v in ex.items() if k != "outcome_latent"}
                  for ex in examples]
    batch2 = r15.round15_collate_executor(no_outcome)
    assert tuple(batch2["outcome_latents"].shape) == (2, 2, 1)
    assert torch.count_nonzero(batch2["outcome_latents"]) == 0


def test_save_and_attach_outcome_latents_roundtrip_and_missing_guard(tmp_path):
    model, _ = _model(seed=35, model="rolece_dense")
    examples = []
    for idx, n_steps in enumerate((2, 1)):
        examples.append({
            "id": f"ex-{idx}",
            "skill": "arith" if n_steps == 2 else "date",
            "prompt_ids": [3, 4],
            "step_masked_ids": [[5, 6]] * n_steps,
            "step_gold_ids": [[5, 6]] * n_steps,
            "step_result_ids": [[7, 2]] * n_steps,
            "step_result_values": [0] * n_steps,
        })
    out = tmp_path / "outcome.pt"
    r15.save_outcome_latents(
        model, examples, None, torch.device("cpu"), str(out),
        split_version="test_split", split_seed=123)
    payload = torch.load(str(out), map_location="cpu", weights_only=False)
    assert payload["round"] == 15
    assert payload["model"] == "rolece_dense"
    assert payload["split_version"] == "test_split"
    assert payload["split_seed"] == 123
    assert set(payload["outcome_latents"]) == {"ex-0", "ex-1"}
    assert tuple(payload["outcome_latents"]["ex-0"].shape) == (2, 128)
    assert tuple(payload["outcome_latents"]["ex-1"].shape) == (1, 128)
    attached = copy.deepcopy(examples)
    r15.attach_outcome_latents(attached, str(out))
    for ex in attached:
        key = ex["id"]
        assert torch.allclose(
            ex["outcome_latent"], payload["outcome_latents"][key])
    broken = copy.deepcopy(attached)
    broken.append(copy.deepcopy(broken[0]))
    broken[-1]["id"] = "missing-id"
    broken[-1].pop("outcome_latent")
    with pytest.raises(SystemExit):
        r15.attach_outcome_latents(broken, str(out))


def test_round15_hooks_patch_and_restore_round1_functions():
    orig_build, orig_loss, orig_collate = (
        fb.build_model, fb.compute_loss, fb.collate_executor)
    with r15.round15_r1_hooks():
        assert fb.build_model is r15.round15_build_model
        assert fb.compute_loss is r15.round15_compute_loss
        assert fb.collate_executor is r15.round15_collate_executor
    assert fb.build_model is orig_build
    assert fb.compute_loss is orig_loss
    assert fb.collate_executor is orig_collate


def test_train_model_smoke_with_round15_hooks():
    class _StubTokenizer:
        def encode(self, text):
            return type("Enc", (), {"ids": [1]})()

    torch.manual_seed(0)
    args = _args("rolejepa_final", 35, ["--steps", "2", "--batch", "4"])
    cfg = r15.config_from_args(args)
    examples = []
    for idx, n_steps in enumerate((2, 1, 2, 1)):
        examples.append({
            "id": f"smoke-{idx}",
            "skill": "arith" if n_steps == 2 else "date",
            "prompt_ids": [3, 4, 5],
            "step_masked_ids": [[6, 7], [8, 9]][:n_steps],
            "step_gold_ids": [[6, 7], [8, 9]][:n_steps],
            "step_result_ids": [[10, 2], [11, 2]][:n_steps],
            "step_result_values": [0] * n_steps,
            "teacher_latent": torch.randn(n_steps, 128),
            "outcome_latent": torch.randn(n_steps, 128),
        })
    with r15.round15_r1_hooks():
        model, params, trainable, elapsed, parts, log = fb.train_model(
            "rolejepa_final", 35, cfg, examples, _StubTokenizer(),
            torch.device("cpu"), log_every=0)
    assert params == 1858560
    assert getattr(model, "jepa_target_mode") == "outcome_rollout"
    for key in ("ce", "jepa", "jepa_same", "jepa_rollout", "sigreg"):
        assert key in parts
        assert torch.isfinite(torch.tensor(parts[key]))
    assert parts["jepa_rollout"] >= 0.0
