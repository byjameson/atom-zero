"""CPU contract tests for Candidate #2 soft outcome-distribution JEPA.

Exercises the opt-in experimental core only (no data/tokenizer load, no GPU,
no frozen scoring): target top-k formula/masking, save/attach/collate
round-trip, stop-grad, invalid-data guards, single-step vs multi-step
supervision, param/config guards, hook patch/restore, and a tiny CPU smoke.
See docs/JEPA_CANDIDATE2_SOFT_OUTCOME.md.
"""
from pathlib import Path
import copy
import sys

import pytest
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import jepa_candidate2_skill_fallback as c2  # noqa: E402
import jepa_applied_round14_skill_fallback as r14  # noqa: E402
import jepa_applied_round1_skill_fallback as fb  # noqa: E402


def _args(model="rolejepa_final", seed=40, extra=None):
    argv = ["--model", model, "--seed", str(seed)]
    if extra:
        argv += list(extra)
    return c2.build_parser().parse_args(argv)


def _model(seed=40, model="rolejepa_final", extra=None):
    torch.manual_seed(seed)
    cfg = c2.config_from_args(_args(model, seed, extra))
    return c2.candidate2_build_model(model, cfg), cfg


def _synthetic_batch(lens, steps=3, seed=0, dim=128, result_len=2,
                     k=16):
    g = torch.Generator().manual_seed(seed)
    batch = len(lens)
    prompt_ids = torch.randint(3, 100, (batch, 4), generator=g)
    prompt_mask = torch.ones(batch, 4)
    step_ids = torch.randint(3, 100, (batch, steps, 3), generator=g)
    step_mask = torch.zeros(batch, steps, 3)
    result_ids = torch.randint(3, 100,
                              (batch, steps, result_len), generator=g)
    result_mask = torch.ones(batch, steps, result_len)
    lengths = torch.tensor(lens, dtype=torch.long)
    for b, L in enumerate(lens):
        for t in range(steps):
            if t < L:
                step_mask[b, t, :] = 1.0
            else:
                step_mask[b, t, 0] = 1.0
    # Synthetic teacher top-k targets (sorted descending logits, unique ids
    # per position from a random full-vocab logits vector).
    full_teacher = torch.randn(batch, steps, result_len, fb.VOCAB_SIZE,
                               generator=g)
    topk_logits, topk_ids = torch.topk(full_teacher, k=k, dim=-1)
    return {
        "prompt_ids": prompt_ids,
        "prompt_mask": prompt_mask,
        "step_ids": step_ids,
        "step_mask": step_mask,
        "result_ids": result_ids,
        "result_mask": result_mask,
        "lengths": lengths,
        "outcome_topk_ids": topk_ids,
        "outcome_topk_logits": topk_logits,
    }


def _example(ex_id, skill, n_steps, result_ids):
    return {
        "id": ex_id,
        "skill": skill,
        "prompt_ids": [3, 4],
        "step_masked_ids": [[5, 6, 7] for _ in range(n_steps)],
        "step_gold_ids": [[5, 8, 7] for _ in range(n_steps)],
        "step_result_ids": result_ids,
        "step_result_values": [0] * n_steps,
    }


def _examples():
    return [
        _example("arith-0", "arith", 2, [[9, 2], [10, 11, 2]]),
        _example("date-0", "date", 1, [[12, 2]]),
    ]


def test_candidate2_constants_match_r14_recipe_and_proposed_fresh_protocol():
    assert c2.CANDIDATE2_ROUND == "candidate2"
    assert c2.CANDIDATE2_SCHEME == "jepa_candidate2_soft_outcome"
    assert c2.CANDIDATE2_TARGET_FORMAT == (
        "jepa_candidate2_soft_outcome_topk_v1")
    assert c2.CANDIDATE2_JEPA_TARGET == "soft_outcome"
    assert c2.CANDIDATE2_STEPS == 32000
    assert c2.CANDIDATE2_DIM == 128
    assert c2.CANDIDATE2_JEPA_WEIGHT == 2.0
    assert c2.CANDIDATE2_SIGREG_WEIGHT == 0.1
    assert c2.CANDIDATE2_TOPK == 16
    assert c2.CANDIDATE2_TEMPERATURE == 1.0
    assert c2.CANDIDATE2_VOCAB_SIZE == 8193 == fb.VOCAB_SIZE
    assert c2.CANDIDATE2_SEEDS == (40, 41, 42, 43, 44)
    assert c2.CANDIDATE2_MODELS == fb.MODELS
    assert c2.CANDIDATE2_E12_SPLIT_VERSION == (
        "skills_v24_applied_candidate2_eval_v1")
    assert c2.CANDIDATE2_E12_SPLIT_SEED == 20261235
    # Exact param parity with frozen Round14 (no new quantity of params).
    assert c2.CANDIDATE2_SHARED_PARAMS == 1725952
    assert c2.CANDIDATE2_PREDICTOR_PARAMS == 65920
    assert c2.CANDIDATE2_PARAMS == 1791872 == r14.ROUND14_PARAMS
    assert c2.CANDIDATE2_PREDICTOR_PARAMS == r14.ROUND14_PREDICTOR_PARAMS


def test_candidate2_config_guards_defaults_and_controls():
    for model in fb.MODELS:
        cfg = c2.config_from_args(_args(model, 40))
        assert cfg["jepa_target"] == "soft_outcome"
        assert cfg["jepa_weight"] == 2.0
        assert cfg["sigreg_weight"] == 0.1
        assert cfg["steps"] == 32000
        assert cfg["batch"] == 64
        assert cfg["dim"] == 128
        assert cfg["outcome_topk"] == 16
        assert cfg["outcome_temperature"] == 1.0
        assert cfg["outcome_loss"] == "topk_soft_ce"
        assert not cfg.get("jepa_predictor_residual", False)
    cfg = c2.config_from_args(
        _args("rolejepa_final", 40,
              ["--outcome-topk", "4", "--outcome-temperature", "2.5"]))
    assert cfg["outcome_topk"] == 4
    assert cfg["outcome_temperature"] == 2.5
    for seed in (41, 42, 43, 44):
        assert c2.config_from_args(
            _args("rolejepa_final", seed))["steps"] == 32000
    for bad_seed in (30, 35, 39, 45):
        with pytest.raises(SystemExit):
            c2.config_from_args(_args("rolejepa_final", bad_seed))
    with pytest.raises(SystemExit):
        c2.config_from_args(
            _args("rolejepa_final", 40, ["--jepa-target", "teacher"]))
    with pytest.raises(SystemExit):
        c2.config_from_args(
            _args("rolejepa_final", 40, ["--jepa-weight", "3.0"]))
    with pytest.raises(SystemExit):
        c2.config_from_args(
            _args("rolejepa_final", 40, ["--sigreg-weight", "0.2"]))
    with pytest.raises(SystemExit):
        c2.config_from_args(
            _args("rolejepa_final", 40, ["--jepa-predictor-residual"]))
    for bad in ("0", "8194"):
        with pytest.raises(SystemExit):
            c2.config_from_args(
                _args("rolejepa_final", 40, ["--outcome-topk", bad]))
    for bad in ("0", "-1", "nan", "inf"):
        with pytest.raises(SystemExit):
            c2.config_from_args(
                _args("rolejepa_final", 40,
                      ["--outcome-temperature", bad]))


def test_candidate2_model_param_counts_and_structure():
    model, cfg = _model()
    total = sum(p.numel() for p in model.parameters())
    assert total == 1791872 == c2.CANDIDATE2_PARAMS
    assert model.jepa_target_mode == "soft_outcome"
    assert sum(p.numel() for p in model.jepa_predictor.parameters()) == 65920
    assert model.outcome_topk_k == 16
    assert model.outcome_temperature == 1.0
    assert isinstance(model.jepa_predictor, torch.nn.Sequential)
    assert len(model.jepa_predictor) == 3
    assert isinstance(model.jepa_predictor[1], torch.nn.GELU)
    # No parameters beyond the shared R14 model + existing predictor.
    assert not hasattr(model, "jepa_rollout")
    assert not hasattr(model, "jepa_role_embed")
    breakdown = fb.param_breakdown(model)
    assert breakdown["trainable"]["jepa_predictor"] == 65920
    for control, want in (("rolece_final", 1725952),
                          ("rolece_dense", 1725952),
                          ("tokenlm", 1330304)):
        cm, _ = _model(40, control)
        assert sum(p.numel() for p in cm.parameters()) == want
        assert not hasattr(cm, "jepa_predictor")
    with pytest.raises((ValueError, AssertionError)):
        c2.candidate2_build_model(
            "rolejepa_final", dict(cfg, jepa_predictor_residual=True))
    with pytest.raises((ValueError, AssertionError)):
        c2.candidate2_build_model(
            "rolejepa_final", dict(cfg, jepa_target="teacher"))
    with pytest.raises((ValueError, AssertionError)):
        c2.candidate2_build_model(
            "rolejepa_final", dict(cfg, outcome_topk=0))
    with pytest.raises((ValueError, AssertionError)):
        c2.candidate2_build_model(
            "rolejepa_final", dict(cfg, outcome_temperature=0.0))
    with pytest.raises((RuntimeError, ValueError)):
        c2.candidate2_build_model(
            "rolejepa_final", dict(cfg, tie_embeddings=False))


def test_topk_soft_ce_formula_equivalence_and_topk_masking():
    g = torch.Generator().manual_seed(7)
    n, vocab, k = 5, 11, 4
    student = torch.randn(n, vocab, generator=g)
    teacher_logits = torch.randn(n, vocab, generator=g)
    tk_logits, tk_ids = torch.topk(teacher_logits, k=k, dim=-1)
    for tau in (1.0, 2.5):
        got = c2.topk_soft_ce(student, tk_ids, tk_logits, tau)
        q = torch.softmax(tk_logits / tau, dim=-1)
        p = torch.softmax(student / tau, dim=-1)
        manual = -(q * torch.log(p.gather(1, tk_ids))).sum(-1) * tau * tau
        assert torch.allclose(got, manual, atol=1e-5)
        manual_lse = tau * tau * (
            torch.logsumexp(student / tau, dim=-1)
            - (q * student.gather(1, tk_ids) / tau).sum(-1))
        assert torch.allclose(got, manual_lse, atol=1e-5)
        # Gradient: top-k gets -(q - p) term, tail gets only p term
        # (full-vocab softmax normalizer is retained; target support is top-k).
        sg = student.clone().requires_grad_(True)
        loss = c2.topk_soft_ce(sg, tk_ids, tk_logits, tau).sum()
        loss.backward()
        expected_grad = tau * p
        expected_grad.scatter_add_(
            1, tk_ids, -tau * q)
        assert torch.allclose(sg.grad, expected_grad, atol=1e-5)
        # Teacher target is stop-grad inside the helper.
        tg = tk_logits.clone().requires_grad_(True)
        sg2 = student.clone().requires_grad_(True)
        c2.topk_soft_ce(sg2, tk_ids, tg, tau).sum().backward()
        assert tg.grad is None
        assert sg2.grad is not None
        assert float(sg2.grad.abs().sum()) > 0.0
    # K=1, tau=1 reduces to standard hard-token cross entropy.
    k1 = c2.topk_soft_ce(student, tk_ids[:, :1], tk_logits[:, :1], 1.0)
    ce1 = F.cross_entropy(student, tk_ids[:, 0], reduction="none")
    assert torch.allclose(k1, ce1, atol=1e-6)
    # K=V, tau=1 is exact cross entropy to the full teacher distribution.
    order = teacher_logits.argsort(dim=-1, descending=True)
    all_logits = teacher_logits.gather(1, order)
    got_full = c2.topk_soft_ce(student, order, all_logits, 1.0)
    q_full = torch.softmax(teacher_logits, dim=-1)
    p_full = torch.softmax(student, dim=-1)
    manual_full = -(
        q_full.gather(1, order)
        * torch.log(p_full.gather(1, order))).sum(-1)
    assert torch.allclose(got_full, manual_full, atol=1e-5)
    assert torch.all(got_full >= 0)
    assert torch.all(k1 >= 0)


def test_loss_formula_equivalence_and_gradient_detachment():
    model, _ = _model(40, "rolejepa_final")
    model.eval()
    batch = _synthetic_batch([1, 2, 3], steps=3, seed=11, result_len=2)
    batch["outcome_topk_logits"].requires_grad_(True)
    total, parts = c2.candidate2_compute_loss(
        model, batch, torch.device("cpu"), use_latent=True,
        jepa_weight=2.0, sigreg_weight=0.1)
    # Independent manual reference for tau=1.
    h_seq = model.rollout(
        batch["prompt_ids"], batch["prompt_mask"],
        batch["step_ids"], batch["step_mask"])
    lengths = batch["lengths"]
    valid = (torch.arange(3).unsqueeze(0) < lengths.unsqueeze(1))
    rows = torch.arange(3)
    last = lengths - 1
    logits_ce = model.decode_logits(
        h_seq[rows, last], batch["result_ids"][rows, last])
    mask_ce = batch["result_mask"][rows, last] > 0.5
    ce = F.cross_entropy(
        logits_ce[mask_ce], batch["result_ids"][rows, last][mask_ce])
    h_valid = h_seq[valid]
    tids_valid = batch["result_ids"][valid]
    tmask_valid = batch["result_mask"][valid] > 0.5
    student_logits = model.decode_logits(
        model.jepa_predictor(h_valid), tids_valid)
    tk_ids = batch["outcome_topk_ids"][valid].long()
    tk_logits = batch["outcome_topk_logits"][valid].detach()
    flat_mask = tmask_valid.reshape(-1)
    q = torch.softmax(
        tk_logits.reshape(-1, 16)[flat_mask], dim=-1)
    p = torch.softmax(
        student_logits.reshape(-1, fb.VOCAB_SIZE)[flat_mask], dim=-1)
    ids_flat = tk_ids.reshape(-1, 16)[flat_mask]
    expected_jepa = -(
        q * torch.log(p.gather(1, ids_flat))).sum(-1).mean()
    sig = fb.sigreg(h_valid)
    expected_total = ce + 2.0 * expected_jepa + 0.1 * sig
    assert torch.allclose(total, expected_total, atol=1e-5)
    assert parts["ce"] == pytest.approx(float(ce.detach()), abs=1e-5)
    assert parts["jepa"] == pytest.approx(
        float(expected_jepa.detach()), abs=1e-5)
    assert parts["sigreg"] == pytest.approx(float(sig.detach()), abs=1e-5)
    assert parts["jepa"] >= 0.0
    # Temperature is honored from the model attribute.
    model.outcome_temperature = 2.5
    total_t, parts_t = c2.candidate2_compute_loss(
        model, batch, torch.device("cpu"), use_latent=True,
        jepa_weight=2.0, sigreg_weight=0.1)
    q_t = torch.softmax(
        tk_logits.reshape(-1, 16)[flat_mask] / 2.5, dim=-1)
    p_t = torch.softmax(
        student_logits.reshape(-1, fb.VOCAB_SIZE)[flat_mask] / 2.5,
        dim=-1)
    exp_jepa_t = -(
        q_t * torch.log(p_t.gather(1, ids_flat))).sum(-1).mean() * 6.25
    assert parts_t["jepa"] == pytest.approx(
        float(exp_jepa_t.detach()), abs=1e-5)
    assert torch.allclose(
        total_t, ce + 2.0 * exp_jepa_t + 0.1 * sig, atol=1e-5)
    # Stop-grad: loaded targets get no gradient; predictor/decoder/readout do.
    model.outcome_temperature = 1.0
    model.zero_grad()
    total2, _ = c2.candidate2_compute_loss(
        model, batch, torch.device("cpu"), use_latent=True)
    total2.backward()
    assert batch["outcome_topk_logits"].grad is None
    assert model.jepa_predictor[0].weight.grad is not None
    assert float(model.jepa_predictor[0].weight.grad.abs().sum()) > 0.0
    assert model.dec_cell[0].weight.grad is not None
    assert float(model.dec_cell[0].weight.grad.abs().sum()) > 0.0
    assert model.encoder.tok.weight.grad is not None
    assert float(model.encoder.tok.weight.grad.abs().sum()) > 0.0


def test_single_step_vs_multistep_and_padding_invariance():
    model, _ = _model(40, "rolejepa_final")
    model.eval()
    g = torch.Generator().manual_seed(19)
    batch, steps, dim, positions, k = 2, 3, 128, 2, 16
    h = torch.randn(batch, steps, dim, generator=g, requires_grad=True)
    result_ids = torch.randint(3, 100, (batch, steps, positions),
                              generator=g)
    result_mask = torch.ones(batch, steps, positions)
    result_mask[0, 0, 1] = 0.0  # padded result position on a valid step
    topk_ids = torch.randint(0, fb.VOCAB_SIZE,
                             (batch, steps, positions, k), generator=g)
    topk_logits = torch.randn(batch, steps, positions, k, generator=g)
    valid = torch.tensor([[True, True, False], [True, False, False]])
    loss = c2.outcome_distribution_loss(
        model, h, result_ids, result_mask, topk_ids, topk_logits, valid)
    loss.backward()
    assert torch.isfinite(loss)
    assert h.grad is not None
    # Arithmetic multi-step: both valid steps receive direct gradient.
    assert float(h.grad[0, 0].abs().sum()) > 0.0
    assert float(h.grad[0, 1].abs().sum()) > 0.0
    assert float(h.grad[1, 0].abs().sum()) > 0.0
    # Padded steps (beyond lengths) receive no gradient.
    assert torch.all(h.grad[0, 2] == 0.0)
    assert torch.all(h.grad[1, 1:] == 0.0)
    # Single-step only (date-like): step 0 gradient nonzero, padded zero.
    h1 = torch.randn(batch, 2, dim, generator=g, requires_grad=True)
    valid1 = torch.tensor([[True, False], [True, False]])
    result_ids1 = result_ids[:, :2]
    result_mask1 = result_mask[:, :2]
    topk_ids1 = topk_ids[:, :2]
    topk_logits1 = topk_logits[:, :2]
    loss1 = c2.outcome_distribution_loss(
        model, h1, result_ids1, result_mask1, topk_ids1, topk_logits1,
        valid1)
    loss1.backward()
    assert torch.isfinite(loss1)
    assert float(h1.grad[:, 0].abs().sum()) > 0.0
    assert torch.all(h1.grad[:, 1] == 0.0)
    # Perturbing padded targets (padded step or padded result position) or
    # padded hidden states does not change the loss.
    with torch.no_grad():
        base = c2.outcome_distribution_loss(
            model, h.detach(), result_ids, result_mask, topk_ids,
            topk_logits, valid)
        h_pad = h.detach().clone()
        h_pad[0, 2] = 999.0
        h_pad[1, 1:] = 999.0
        ids_pad = topk_ids.clone()
        logits_pad = topk_logits.clone()
        ids_pad[0, 2] = 0
        logits_pad[0, 2] = 123.0
        ids_pad[1, 1:] = 0
        logits_pad[1, 1:] = -77.0
        ids_pad[0, 0, 1] = 5
        logits_pad[0, 0, 1] = 55.0
        pert = c2.outcome_distribution_loss(
            model, h_pad, result_ids, result_mask, ids_pad, logits_pad,
            valid)
        assert torch.allclose(base, pert, atol=1e-6)
    # Both step-0 and step-1 targets affect a 2-step arithmetic batch.
    batch2 = _synthetic_batch([2, 2], steps=2, seed=15, result_len=2)
    with torch.no_grad():
        _, parts = c2.candidate2_compute_loss(
            model, batch2, torch.device("cpu"), use_latent=True)
        b0 = copy.deepcopy(batch2)
        b0["outcome_topk_logits"][:, 0, :, 0] += 2.0
        _, parts0 = c2.candidate2_compute_loss(
            model, b0, torch.device("cpu"), use_latent=True)
        b1 = copy.deepcopy(batch2)
        b1["outcome_topk_logits"][:, 1, :, 0] += 2.0
        _, parts1 = c2.candidate2_compute_loss(
            model, b1, torch.device("cpu"), use_latent=True)
    assert parts0["jepa"] != pytest.approx(parts["jepa"], abs=1e-6)
    assert parts1["jepa"] != pytest.approx(parts["jepa"], abs=1e-6)


def test_save_attach_collate_roundtrip_and_teacher_forward_provenance(tmp_path):
    model, _ = _model(40, "rolece_dense")
    model.train()
    examples = _examples()
    out = tmp_path / "outcome_topk.pt"
    c2.save_outcome_topk(
        model, examples, None, torch.device("cpu"), str(out),
        topk=4, temperature=1.5, split_version="test_split",
        split_seed=123, chunk_size=1)  # chunk_size=1 exercises multi-chunk
    # Save is no-grad/eval and restores training mode with no param grads.
    assert model.training is True
    assert all(p.grad is None for p in model.parameters())
    payload = torch.load(str(out), map_location="cpu", weights_only=False)
    assert payload["format"] == c2.CANDIDATE2_TARGET_FORMAT
    assert payload["round"] == "candidate2"
    assert payload["scheme"] == c2.CANDIDATE2_SCHEME
    assert payload["model"] == "rolece_dense"
    assert payload["split_version"] == "test_split"
    assert payload["split_seed"] == 123
    assert payload["topk"] == 4
    assert payload["temperature"] == 1.5
    assert payload["vocab_size"] == 8193
    assert payload["example_count"] == 2
    assert payload["step_outcome_count"] == 3
    assert payload["result_position_count"] == 2 + 3 + 2
    assert len(payload["example_ids_sha256"]) == 64
    assert set(payload["targets"]) == {"arith-0", "date-0"}
    # Verify stored top-k exactly equals teacher forward decode top-k.
    model.eval()
    with torch.no_grad():
        for ex in examples:
            single = fb.collate_executor([ex], device=torch.device("cpu"))
            hs = model.rollout(
                single["prompt_ids"], single["prompt_mask"],
                single["step_ids"], single["step_mask"])
            entry = payload["targets"][ex["id"]]
            assert tuple(entry["topk_ids"].shape) == (
                len(ex["step_result_ids"]),
                max(len(ids) for ids in ex["step_result_ids"]), 4)
            assert entry["result_lengths"].tolist() == [
                len(ids) for ids in ex["step_result_ids"]]
            for t, result_ids in enumerate(ex["step_result_ids"]):
                logits_t = model.decode_logits(
                    hs[0, t].unsqueeze(0),
                    torch.tensor([result_ids], dtype=torch.long))[0]
                exp_logits, exp_ids = torch.topk(logits_t, k=4, dim=-1)
                L = len(result_ids)
                assert torch.equal(
                    entry["topk_ids"][t, :L].long(), exp_ids)
                assert torch.allclose(
                    entry["topk_logits"][t, :L], exp_logits, atol=1e-5)
                if L < entry["topk_ids"].shape[1]:
                    assert torch.all(
                        entry["topk_ids"][t, L:] == 0)
                    assert torch.all(
                        entry["topk_logits"][t, L:] == 0.0)
    # Attach works on fresh copies, detached CPU tensors, exact round-trip.
    fresh = copy.deepcopy(examples)
    c2.attach_outcome_topk(
        fresh, str(out), expected_k=4, expected_temperature=1.5)
    for ex in fresh:
        entry = ex["outcome_topk"]
        stored = payload["targets"][ex["id"]]
        assert torch.equal(entry["topk_ids"], stored["topk_ids"])
        assert torch.allclose(
            entry["topk_logits"], stored["topk_logits"])
        assert torch.equal(
            entry["result_lengths"], stored["result_lengths"])
        assert not entry["topk_logits"].requires_grad
        assert not entry["topk_ids"].requires_grad
    loaded = c2.load_outcome_topk(
        str(out), expected_k=4, expected_temperature=1.5,
        expected_split_version="test_split", expected_split_seed=123)
    assert loaded["example_count"] == 2
    # Collate pads steps/result positions across a mixed batch.
    batch = c2.candidate2_collate_executor(fresh)
    assert tuple(batch["outcome_topk_ids"].shape) == (2, 2, 3, 4)
    assert tuple(batch["outcome_topk_logits"].shape) == (2, 2, 3, 4)
    assert batch["outcome_topk_ids"].dtype == torch.long
    assert batch["outcome_topk_logits"].dtype == torch.float32
    arith = payload["targets"]["arith-0"]
    assert torch.equal(
        batch["outcome_topk_ids"][0, 0, :2], arith["topk_ids"][0, :2].long())
    assert torch.equal(
        batch["outcome_topk_ids"][0, 1, :3], arith["topk_ids"][1, :3].long())
    assert torch.all(batch["outcome_topk_ids"][0, 0, 2:] == 0)
    date = payload["targets"]["date-0"]
    assert torch.equal(
        batch["outcome_topk_ids"][1, 0, :2], date["topk_ids"][0, :2].long())
    assert torch.all(batch["outcome_topk_ids"][1, 0, 2:] == 0)
    assert torch.all(batch["outcome_topk_ids"][1, 1] == 0)
    # Reordering examples preserves per-id attachment.
    reordered = [copy.deepcopy(fresh[1]), copy.deepcopy(fresh[0])]
    batch_r = c2.candidate2_collate_executor(reordered, device=torch.device("cpu"))
    assert torch.equal(
        batch_r["outcome_topk_ids"][0, 0, :2],
        date["topk_ids"][0, :2].long())
    assert torch.equal(
        batch_r["outcome_topk_ids"][1, 1, :3],
        arith["topk_ids"][1, :3].long())


def test_invalid_target_file_and_collate_guards(tmp_path):
    model, _ = _model(40, "rolece_dense")
    examples = _examples()
    out = tmp_path / "topk.pt"
    c2.save_outcome_topk(
        model, examples, None, torch.device("cpu"), str(out),
        topk=4, temperature=1.0, split_version="s", split_seed=1)
    with pytest.raises(SystemExit):
        c2.load_outcome_topk(tmp_path / "missing.pt")
    with pytest.raises(SystemExit):
        c2.load_outcome_topk(str(out), expected_k=8)
    with pytest.raises(SystemExit):
        c2.load_outcome_topk(str(out), expected_temperature=2.0)
    with pytest.raises(SystemExit):
        c2.load_outcome_topk(
            str(out), expected_split_version="other_split")
    with pytest.raises(SystemExit):
        c2.load_outcome_topk(str(out), expected_split_seed=999)
    with pytest.raises(SystemExit):
        c2.attach_outcome_topk(examples, str(out), expected_k=8)
    # Missing example id fails closed.
    broken = copy.deepcopy(examples)
    broken.append(copy.deepcopy(broken[0]))
    broken[-1]["id"] = "missing-id"
    with pytest.raises(SystemExit):
        c2.attach_outcome_topk(broken, str(out))
    # Step count and result length mismatches fail closed.
    bad_steps = copy.deepcopy(examples)
    bad_steps[0]["step_masked_ids"] = bad_steps[0]["step_masked_ids"][:1]
    with pytest.raises(SystemExit):
        c2.attach_outcome_topk(bad_steps, str(out))
    bad_len = copy.deepcopy(examples)
    bad_len[0]["step_result_ids"][0] = [9, 2, 2]
    with pytest.raises(SystemExit):
        c2.attach_outcome_topk(bad_len, str(out))
    # Partial target presence in collate is fail-closed.
    attached = copy.deepcopy(examples)
    c2.attach_outcome_topk(attached, str(out))
    mixed = [copy.deepcopy(attached[0]),
             {k: v for k, v in attached[1].items() if k != "outcome_topk"}]
    with pytest.raises(ValueError):
        c2.candidate2_collate_executor(mixed)
    no_targets = c2.candidate2_collate_executor(
        [{k: v for k, v in ex.items() if k != "outcome_topk"}
         for ex in attached])
    assert "outcome_topk_ids" not in no_targets
    # Corrupt payload variants fail closed in load/attach.
    good = torch.load(str(out), map_location="cpu", weights_only=False)
    corruptions = []
    d = copy.deepcopy(good)
    d["format"] = "wrong"
    corruptions.append(d)
    d = copy.deepcopy(good)
    d["model"] = "rolejepa_final"
    corruptions.append(d)
    d = copy.deepcopy(good)
    d["topk"] = 8
    corruptions.append(d)
    d = copy.deepcopy(good)
    d["temperature"] = 0.0
    corruptions.append(d)
    d = copy.deepcopy(good)
    d["vocab_size"] = 100
    corruptions.append(d)
    d = copy.deepcopy(good)
    d["targets"]["arith-0"]["topk_logits"][0, 0, 0] = float("nan")
    corruptions.append(d)
    d = copy.deepcopy(good)
    d["targets"]["arith-0"]["topk_ids"][0, 0, 0] = 99999
    corruptions.append(d)
    d = copy.deepcopy(good)
    d["targets"]["arith-0"]["topk_logits"][0, 0, 0] = -1e9  # breaks order
    corruptions.append(d)
    d = copy.deepcopy(good)
    d["targets"]["arith-0"]["result_lengths"][0] = 99
    corruptions.append(d)
    for index, bad_payload in enumerate(corruptions):
        bad_path = tmp_path / f"bad_{index}.pt"
        torch.save(bad_payload, str(bad_path))
        with pytest.raises(SystemExit):
            c2.load_outcome_topk(str(bad_path))
    # Save-time guard.
    with pytest.raises(ValueError):
        c2.save_outcome_topk(
            model, examples, None, torch.device("cpu"),
            str(tmp_path / "x.pt"), topk=0)
    with pytest.raises(ValueError):
        c2.save_outcome_topk(
            model, examples, None, torch.device("cpu"),
            str(tmp_path / "x.pt"), topk=4, temperature=0.0)


def test_loss_requires_targets_mode_shapes_and_controls_unchanged():
    model, _ = _model(40, "rolejepa_final")
    model.eval()
    batch = _synthetic_batch([2, 2], steps=2, seed=13, result_len=2)
    no_target = {k: v for k, v in batch.items()
                 if not k.startswith("outcome_topk_")}
    with pytest.raises(RuntimeError):
        c2.candidate2_compute_loss(
            model, no_target, torch.device("cpu"), use_latent=True)
    bad_width = copy.deepcopy(batch)
    bad_width["outcome_topk_ids"] = bad_width["outcome_topk_ids"][..., :8]
    bad_width["outcome_topk_logits"] = bad_width["outcome_topk_logits"][..., :8]
    with pytest.raises(RuntimeError):
        c2.candidate2_compute_loss(
            model, bad_width, torch.device("cpu"), use_latent=True)
    bad_positions = copy.deepcopy(batch)
    bad_positions["outcome_topk_ids"] = bad_positions[
        "outcome_topk_ids"][:, :, :1]
    bad_positions["outcome_topk_logits"] = bad_positions[
        "outcome_topk_logits"][:, :, :1]
    with pytest.raises(RuntimeError):
        c2.candidate2_compute_loss(
            model, bad_positions, torch.device("cpu"), use_latent=True)
    bad_steps = copy.deepcopy(batch)
    bad_steps["outcome_topk_ids"] = bad_steps[
        "outcome_topk_ids"][:, :1]
    bad_steps["outcome_topk_logits"] = bad_steps[
        "outcome_topk_logits"][:, :1]
    with pytest.raises(RuntimeError):
        c2.candidate2_compute_loss(
            model, bad_steps, torch.device("cpu"), use_latent=True)
    orig_mode = model.jepa_target_mode
    model.jepa_target_mode = "teacher"
    with pytest.raises(RuntimeError):
        c2.candidate2_compute_loss(
            model, batch, torch.device("cpu"), use_latent=True)
    model.jepa_target_mode = orig_mode
    orig_k = model.outcome_topk_k
    model.outcome_topk_k = 0
    with pytest.raises(RuntimeError):
        c2.candidate2_compute_loss(
            model, batch, torch.device("cpu"), use_latent=True)
    model.outcome_topk_k = orig_k
    orig_tau = model.outcome_temperature
    model.outcome_temperature = 0.0
    with pytest.raises(RuntimeError):
        c2.candidate2_compute_loss(
            model, batch, torch.device("cpu"), use_latent=True)
    model.outcome_temperature = orig_tau
    empty_mask = copy.deepcopy(batch)
    empty_mask["result_mask"] = torch.zeros_like(batch["result_mask"])
    with pytest.raises(RuntimeError):
        c2.candidate2_compute_loss(
            model, empty_mask, torch.device("cpu"), use_latent=True)
    # Controls use the frozen Round14/Round1 CE path unchanged and need no
    # outcome targets.
    for control, dense in (("rolece_final", False), ("rolece_dense", True)):
        control_model, _ = _model(40, control)
        control_model.eval()
        total_c2, parts_c2 = c2.candidate2_compute_loss(
            control_model, no_target, torch.device("cpu"),
            use_latent=False, dense_ce=dense)
        total_fb, parts_fb = fb.compute_loss(
            control_model, no_target, torch.device("cpu"),
            use_latent=False, dense_ce=dense)
        assert torch.allclose(total_c2, total_fb, atol=1e-7)
        assert parts_c2 == parts_fb
        assert set(parts_c2) == {"ce"}


def test_candidate2_hooks_patch_and_restore_round1_functions():
    orig_build, orig_loss, orig_collate = (
        fb.build_model, fb.compute_loss, fb.collate_executor)
    with c2.candidate2_r1_hooks():
        assert fb.build_model is c2.candidate2_build_model
        assert fb.compute_loss is c2.candidate2_compute_loss
        assert fb.collate_executor is c2.candidate2_collate_executor
    assert fb.build_model is orig_build
    assert fb.compute_loss is orig_loss
    assert fb.collate_executor is orig_collate
    with pytest.raises(RuntimeError):
        with c2.candidate2_r1_hooks():
            assert fb.build_model is c2.candidate2_build_model
            raise RuntimeError("boom")
    assert fb.build_model is orig_build
    assert fb.compute_loss is orig_loss
    assert fb.collate_executor is orig_collate


def test_train_model_cpu_smoke_with_candidate2_hooks():
    class _StubTokenizer:
        def encode(self, text):
            return type("Enc", (), {"ids": [1]})()
    torch.manual_seed(0)
    args = _args(
        "rolejepa_final", 40,
        ["--steps", "2", "--batch", "4", "--outcome-topk", "4"])
    cfg = c2.config_from_args(args)
    examples = []
    for idx, n_steps in enumerate((2, 1, 2, 1)):
        result_ids = [[10, 2], [11, 2]][:n_steps]
        max_len = max(len(ids) for ids in result_ids)
        target_ids = torch.zeros(n_steps, max_len, 4, dtype=torch.int64)
        target_logits = torch.zeros(n_steps, max_len, 4)
        for t in range(n_steps):
            L = len(result_ids[t])
            ids_t = (torch.arange(L).unsqueeze(1) * 4
                     + torch.arange(4)).remainder(fb.VOCAB_SIZE)
            target_ids[t, :L] = ids_t
            values = torch.randn(L, 4)
            target_logits[t, :L] = values.sort(
                dim=-1, descending=True).values
            # Pair sorted logits with distinct sorted-order ids.
            target_ids[t, :L] = ids_t.gather(
                1, values.argsort(dim=-1, descending=True))
        examples.append({
            "id": f"smoke-{idx}",
            "skill": "arith" if n_steps == 2 else "date",
            "prompt_ids": [3, 4, 5],
            "step_masked_ids": [[6, 7], [8, 9]][:n_steps],
            "step_gold_ids": [[6, 7], [8, 9]][:n_steps],
            "step_result_ids": result_ids,
            "step_result_values": [0] * n_steps,
            "outcome_topk": {
                "topk_ids": target_ids,
                "topk_logits": target_logits,
                "result_lengths": torch.tensor(
                    [len(ids) for ids in result_ids], dtype=torch.int32),
            },
        })
    with c2.candidate2_r1_hooks():
        model, params, trainable, elapsed, parts, log = fb.train_model(
            "rolejepa_final", 40, cfg, examples, _StubTokenizer(),
            torch.device("cpu"), log_every=0)
    assert params == 1791872 == trainable
    assert getattr(model, "jepa_target_mode") == "soft_outcome"
    assert model.outcome_topk_k == 4
    for key in ("ce", "jepa", "sigreg"):
        assert key in parts
        assert torch.isfinite(torch.tensor(parts[key]))
    assert parts["jepa"] >= 0.0
    assert model.jepa_predictor[0].weight.grad is not None
    assert float(model.jepa_predictor[0].weight.grad.abs().sum()) > 0.0
