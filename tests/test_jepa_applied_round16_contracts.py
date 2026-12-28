"""CPU contract tests for Applied Round16 Candidate #2 soft-outcome JEPA.

Covers the frozen Round16 core protocol (K=16, tau=1.0, weights 2.0/0.1,
params 1,791,872, seeds 40-44, E12 split), strict target provenance guards,
checkpoint save/load wrapper (round=16 and legacy soft_outcome), the frozen
E12 manifest/prompt-hash pins and deterministic regeneration, zero overlap
with source/aug/legacy and consumed E1-E11, aggregate strict per-family G2 +
ceiling + PASS/PARTIAL/NO-GO logic, top-k provenance rejection cases, driver
command generation/order and the bundle script builder.  No GPU/Lium training
and no capability claim.
"""
from pathlib import Path
import ast
import copy
import hashlib
import json
import re
import sys

import pytest
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import jepa_applied_round16_skill_fallback as r16  # noqa: E402
import jepa_applied_round16_eval as r16eval  # noqa: E402
import jepa_applied_round16_aggregate as r16agg  # noqa: E402
import jepa_applied_round16_driver as r16drv  # noqa: E402
import jepa_applied_round16_bundle as r16bundle  # noqa: E402
import jepa_applied_round1_skill_fallback as fb  # noqa: E402


def _args(model="rolejepa_final", seed=40, extra=None):
    argv = ["--model", model, "--seed", str(seed)]
    if extra:
        argv += list(extra)
    return r16.build_parser().parse_args(argv)


def _model(seed=40, model="rolejepa_final"):
    torch.manual_seed(seed)
    cfg = r16.config_from_args(_args(model, seed))
    return r16.round16_build_model(model, cfg), cfg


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
    full_teacher = torch.randn(batch, steps, result_len, fb.VOCAB_SIZE,
                               generator=g)
    topk_logits, topk_ids = torch.topk(full_teacher, k=k, dim=-1)
    return {
        "prompt_ids": prompt_ids, "prompt_mask": prompt_mask,
        "step_ids": step_ids, "step_mask": step_mask,
        "result_ids": result_ids, "result_mask": result_mask,
        "lengths": lengths,
        "outcome_topk_ids": topk_ids, "outcome_topk_logits": topk_logits,
    }


def _example(ex_id, skill, n_steps, result_ids):
    return {
        "id": ex_id, "skill": skill,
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


def test_round16_constants_and_frozen_protocol():
    assert r16.ROUND16_ROUND == 16
    assert r16.ROUND16_SCHEME == "jepa_applied_round16_soft_outcome"
    assert r16.ROUND16_TARGET_FORMAT == (
        "jepa_candidate2_soft_outcome_topk_v1")
    assert r16.ROUND16_OUTCOME_LOSS == "topk_soft_ce"
    assert r16.ROUND16_JEPA_TARGET == "soft_outcome"
    assert r16.ROUND16_STEPS == 32000
    assert r16.ROUND16_DIM == 128
    assert r16.ROUND16_JEPA_WEIGHT == 2.0
    assert r16.ROUND16_SIGREG_WEIGHT == 0.1
    assert r16.ROUND16_TOPK == 16
    assert r16.ROUND16_TEMPERATURE == 1.0
    assert r16.ROUND16_VOCAB_SIZE == 8193 == fb.VOCAB_SIZE
    assert r16.ROUND16_SHARED_PARAMS == 1725952
    assert r16.ROUND16_PREDICTOR_PARAMS == 65920
    assert r16.ROUND16_PARAMS == 1791872
    assert r16.ROUND16_SEEDS == (40, 41, 42, 43, 44)
    assert r16.ROUND16_MODELS == fb.MODELS
    assert r16.ROUND16_E12_SPLIT_VERSION == (
        "skills_v24_applied_candidate2_eval_v1")
    assert r16.ROUND16_E12_SPLIT_SEED == 20261235


def test_round16_config_guards_defaults_and_controls():
    for model in fb.MODELS:
        cfg = r16.config_from_args(_args(model, 40))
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
        for key, want in r16agg.EXPECTED_CONFIG.items():
            assert cfg[key] == want, f"config {key} mismatch"
    for seed in (41, 42, 43, 44):
        assert r16.config_from_args(_args("rolejepa_final", seed))[
            "steps"] == 32000
    for bad_seed in (0, 30, 35, 39, 45):
        with pytest.raises(SystemExit):
            r16.config_from_args(_args("rolejepa_final", bad_seed))
    with pytest.raises(SystemExit):
        r16.config_from_args(
            _args("rolejepa_final", 40, ["--jepa-target", "teacher"]))
    with pytest.raises(SystemExit):
        r16.config_from_args(
            _args("rolejepa_final", 40, ["--jepa-weight", "3.0"]))
    with pytest.raises(SystemExit):
        r16.config_from_args(
            _args("rolejepa_final", 40, ["--sigreg-weight", "0.2"]))
    with pytest.raises(SystemExit):
        r16.config_from_args(
            _args("rolejepa_final", 40, ["--jepa-predictor-residual"]))
    for bad in ("0", "8194"):
        with pytest.raises(SystemExit):
            r16.config_from_args(
                _args("rolejepa_final", 40, ["--outcome-topk", bad]))
    for bad in ("0", "-1", "nan", "inf"):
        with pytest.raises(SystemExit):
            r16.config_from_args(
                _args("rolejepa_final", 40,
                      ["--outcome-temperature", bad]))
    parser = r16.build_parser()
    args = parser.parse_args([])
    assert args.seed == 0
    assert Path(args.eval_manifest) == r16eval.E12_MANIFEST_PATH
    assert args.out == ""
    assert not hasattr(args, "product")


def test_round16_model_params_structure_and_save_model_guard():
    model, cfg = _model()
    assert sum(p.numel() for p in model.parameters()) == 1791872
    assert model.jepa_target_mode == "soft_outcome"
    assert model.model_name == "rolejepa_final"
    assert sum(p.numel() for p in model.jepa_predictor.parameters()) == 65920
    assert model.outcome_topk_k == 16
    assert model.outcome_temperature == 1.0
    assert isinstance(model.jepa_predictor, torch.nn.Sequential)
    assert len(model.jepa_predictor) == 3
    assert isinstance(model.jepa_predictor[1], torch.nn.GELU)
    assert not hasattr(model, "jepa_rollout")
    assert not hasattr(model, "jepa_role_embed")
    breakdown = fb.param_breakdown(model)["trainable"]
    assert breakdown["jepa_predictor"] == 65920
    for control, want in (("rolece_final", 1725952),
                          ("rolece_dense", 1725952),
                          ("tokenlm", 1330304)):
        cm, _ = _model(40, control)
        assert sum(p.numel() for p in cm.parameters()) == want
        assert cm.model_name == control
        assert not hasattr(cm, "jepa_predictor")
    with pytest.raises((ValueError, AssertionError)):
        r16.round16_build_model(
            "rolejepa_final", dict(cfg, jepa_predictor_residual=True))
    with pytest.raises((ValueError, AssertionError)):
        r16.round16_build_model(
            "rolejepa_final", dict(cfg, jepa_target="teacher"))
    with pytest.raises((ValueError, AssertionError)):
        r16.round16_build_model("rolejepa_final", dict(cfg, outcome_topk=0))
    with pytest.raises((ValueError, AssertionError)):
        r16.round16_build_model(
            "rolejepa_final", dict(cfg, outcome_temperature=0.0))
    # save_outcome_topk must reject a non-dense model (model_name attr).
    cf, _ = _model(40, "rolece_final")
    with pytest.raises(ValueError):
        r16.save_outcome_topk(
            cf, _examples(), None, torch.device("cpu"),
            str(Path("unused.pt")), seed=40)


def test_topk_soft_ce_formula_equivalence_temperature_and_topk_masking():
    g = torch.Generator().manual_seed(7)
    n, vocab, k = 5, 11, 4
    student = torch.randn(n, vocab, generator=g)
    teacher_logits = torch.randn(n, vocab, generator=g)
    tk_logits, tk_ids = torch.topk(teacher_logits, k=k, dim=-1)
    for tau in (1.0, 2.5):
        got = r16.topk_soft_ce(student, tk_ids, tk_logits, tau)
        q = torch.softmax(tk_logits / tau, dim=-1)
        p = torch.softmax(student / tau, dim=-1)
        manual = -(q * torch.log(p.gather(1, tk_ids))).sum(-1) * tau * tau
        assert torch.allclose(got, manual, atol=1e-5)
        lse = tau * tau * (
            torch.logsumexp(student / tau, dim=-1)
            - (q * student.gather(1, tk_ids) / tau).sum(-1))
        assert torch.allclose(got, lse, atol=1e-5)
    # K=1, tau=1 equals hard-token CE on teacher argmax.
    tk1_ids = tk_ids[:, :1]
    tk1_logits = tk_logits[:, :1]
    got = r16.topk_soft_ce(student, tk1_ids, tk1_logits, 1.0)
    assert torch.allclose(
        got, F.cross_entropy(student, tk1_ids[:, 0], reduction="none"))
    # K=8193 equals full CE against full teacher distribution.
    full_logits = torch.randn(3, 9, generator=g)
    full_ids = torch.argsort(full_logits, dim=-1, descending=True)
    sorted_logits = torch.gather(full_logits, 1, full_ids)
    st = torch.randn(3, 9, generator=g)
    got = r16.topk_soft_ce(st, full_ids, sorted_logits, 1.0)
    want = -(torch.softmax(full_logits, -1)
             * torch.log_softmax(st, -1)).sum(-1)
    assert torch.allclose(got, want, atol=1e-5)


def test_loss_formula_and_step0_step1_masking_and_stop_grad():
    model, _ = _model(seed=40, model="rolejepa_final")
    model.eval()
    batch = _synthetic_batch([1, 2], steps=2, seed=11, result_len=2)
    total, parts = r16.round16_compute_loss(
        model, batch, torch.device("cpu"), use_latent=True)
    assert set(parts) == {"ce", "jepa", "sigreg"}
    assert all(torch.isfinite(torch.tensor(parts[k]))
               for k in ("ce", "jepa", "sigreg"))
    assert parts["jepa"] >= 0.0 and parts["sigreg"] >= 0.0
    total_manual = (parts["ce"] + 2.0 * parts["jepa"]
                    + 0.1 * parts["sigreg"])
    assert total.item() == pytest.approx(total_manual, abs=1e-4)
    # Outcome loss uses step 0 and step 1 for arith row; date step 1 padding
    # ignored. Changing padded target positions/steps cannot change loss.
    changed = copy.deepcopy(batch)
    changed["outcome_topk_logits"][0, 1, 1] += 50.0
    changed["outcome_topk_ids"][0, 1, 1] = 777
    t2, p2 = r16.round16_compute_loss(
        model, changed, torch.device("cpu"), use_latent=True)
    assert p2["jepa"] == pytest.approx(parts["jepa"], abs=1e-6)
    assert torch.allclose(total, t2, atol=1e-6)
    # Student predictor/decoder/readout get gradients; target tensors do not.
    model.zero_grad()
    total.backward()
    assert batch["outcome_topk_logits"].grad is None
    assert model.jepa_predictor[0].weight.grad is not None
    assert float(model.jepa_predictor[0].weight.grad.abs().sum()) > 0
    assert model.dec_cell[0].weight.grad is not None
    assert float(model.dec_cell[0].weight.grad.abs().sum()) > 0
    assert model.encoder.tok.weight.grad is not None
    # Missing targets / wrong mode fail closed; controls need no targets.
    no_t = {k: v for k, v in batch.items() if not k.startswith("outcome_topk")}
    with pytest.raises(RuntimeError):
        r16.round16_compute_loss(
            model, no_t, torch.device("cpu"), use_latent=True)
    model.jepa_target_mode = "teacher"
    with pytest.raises(RuntimeError):
        r16.round16_compute_loss(
            model, batch, torch.device("cpu"), use_latent=True)
    control, _ = _model(seed=40, model="rolece_final")
    ctotal, cparts = r16.round16_compute_loss(
        control, no_t, torch.device("cpu"), use_latent=False)
    assert set(cparts) == {"ce"}
    assert torch.isfinite(ctotal)
    dense, _ = _model(seed=40, model="rolece_dense")
    dtotal, dparts = r16.round16_compute_loss(
        dense, no_t, torch.device("cpu"), use_latent=False, dense_ce=True)
    assert set(dparts) == {"ce"} and torch.isfinite(dtotal)


def test_save_attach_collate_roundtrip_metadata_and_fail_closed_guards(
        tmp_path):
    model, _ = _model(seed=40, model="rolece_dense")
    examples = _examples()
    out = tmp_path / "outcome_s40.pt"
    ckpt_sha = "b" * 64
    r16.save_outcome_topk(
        model, examples, None, torch.device("cpu"), str(out),
        split_version=fb.SPLIT_VERSION, split_seed=fb.SPLIT_SEED,
        seed=40, teacher_checkpoint_sha256=ckpt_sha,
        model_name="rolece_dense")
    payload = torch.load(str(out), map_location="cpu", weights_only=False)
    assert payload["format"] == "jepa_candidate2_soft_outcome_topk_v1"
    assert payload["round"] == 16
    assert payload["scheme"] == "jepa_applied_round16_soft_outcome"
    assert payload["model"] == "rolece_dense"
    assert payload["outcome_loss"] == "topk_soft_ce"
    assert payload["topk"] == 16 and payload["temperature"] == 1.0
    assert payload["teacher_seed"] == 40
    assert payload["teacher_checkpoint_sha256"] == ckpt_sha
    assert payload["example_count"] == 2
    assert payload["step_outcome_count"] == 3
    assert payload["result_position_count"] == 7
    assert set(payload["targets"]) == {"arith-0", "date-0"}
    assert tuple(payload["targets"]["arith-0"]["topk_ids"].shape) == (2, 3, 16)
    assert tuple(payload["targets"]["date-0"]["topk_ids"].shape) == (1, 2, 16)
    # Manual provenance: saved top-k ids/logits equal dense decode top-k.
    model.eval()
    with torch.no_grad():
        batch = r16.round16_collate_executor(examples)
        hs = model.rollout(batch["prompt_ids"], batch["prompt_mask"],
                           batch["step_ids"], batch["step_mask"])
        logits, ids = r16.step_result_topk_logits(
            model, hs, batch["result_ids"], topk=16)
    ex = examples[0]
    L0 = len(ex["step_result_ids"][0])
    assert torch.equal(payload["targets"]["arith-0"]["topk_ids"][0, :L0],
                       ids[0, 0, :L0].to(torch.int32))
    assert torch.allclose(payload["targets"]["arith-0"]["topk_logits"][0, :L0],
                          logits[0, 0, :L0].to(torch.float32), atol=1e-5)
    # Attach validates exact teacher seed/provenance and returns payload data.
    attached = copy.deepcopy(examples)
    data = r16.attach_outcome_topk(
        attached, str(out), expected_k=16, expected_temperature=1.0,
        expected_split_version=fb.SPLIT_VERSION,
        expected_split_seed=fb.SPLIT_SEED, expected_seed=40)
    assert data["round"] == 16
    for item in attached:
        entry = item["outcome_topk"]
        assert not entry["topk_logits"].requires_grad
        assert torch.equal(entry["topk_ids"],
                           payload["targets"][item["id"]]["topk_ids"])
    with pytest.raises(SystemExit):
        r16.attach_outcome_topk(
            copy.deepcopy(examples), str(out), expected_seed=41)
    with pytest.raises(SystemExit):
        r16.attach_outcome_topk(
            copy.deepcopy(examples), str(out), expected_k=8)
    with pytest.raises(SystemExit):
        r16.attach_outcome_topk(
            copy.deepcopy(examples), str(out), expected_temperature=2.0)

    def _rewrite(mutate):
        bad = copy.deepcopy(payload)
        mutate(bad)
        path = tmp_path / "bad_target.pt"
        torch.save(bad, str(path))
        return path

    with pytest.raises(SystemExit):
        r16.load_outcome_topk(_rewrite(
            lambda d: d.update(example_ids_sha256="0" * 64)))
    with pytest.raises(SystemExit):
        r16.load_outcome_topk(_rewrite(
            lambda d: d.update(result_position_count=999)))
    with pytest.raises(SystemExit):
        r16.load_outcome_topk(_rewrite(
            lambda d: d.update(step_outcome_count=999)))
    with pytest.raises(SystemExit):
        r16.load_outcome_topk(_rewrite(
            lambda d: d.update(round=15)))

    def dup_nonadjacent(d):
        ids = d["targets"]["arith-0"]["topk_ids"]
        ids[0, 0, 2] = ids[0, 0, 0]
    with pytest.raises(SystemExit):
        r16.load_outcome_topk(_rewrite(dup_nonadjacent))

    def padded_nonzero(d):
        d["targets"]["arith-0"]["topk_ids"][0, 2, 0] = 5
    with pytest.raises(SystemExit):
        r16.load_outcome_topk(_rewrite(padded_nonzero))
    with pytest.raises(SystemExit):
        r16.load_outcome_topk(_rewrite(
            lambda d: d.pop("teacher_checkpoint_sha256")))
    with pytest.raises(SystemExit):
        r16.load_outcome_topk(_rewrite(
            lambda d: d.update(scheme="wrong")))
    # Collation: partial targets rejected; full targets padded to batch dims.
    batch = r16.round16_collate_executor(attached)
    assert tuple(batch["outcome_topk_ids"].shape) == (2, 2, 3, 16)
    assert tuple(batch["outcome_topk_logits"].shape) == (2, 2, 3, 16)
    partial = [copy.deepcopy(ex) for ex in attached]
    partial[0].pop("outcome_topk")
    with pytest.raises(ValueError):
        r16.round16_collate_executor(partial)
    none = [{k: v for k, v in ex.items() if k != "outcome_topk"}
            for ex in attached]
    b2 = r16.round16_collate_executor(none)
    assert "outcome_topk_ids" not in b2 and "outcome_topk_logits" not in b2


def test_round16_hooks_patch_and_restore_and_smoke_train():
    orig_build, orig_loss, orig_collate = (
        fb.build_model, fb.compute_loss, fb.collate_executor)
    with r16.round16_r1_hooks():
        assert fb.build_model is r16.round16_build_model
        assert fb.compute_loss is r16.round16_compute_loss
        assert fb.collate_executor is r16.round16_collate_executor
    assert fb.build_model is orig_build
    assert fb.compute_loss is orig_loss
    assert fb.collate_executor is orig_collate
    try:
        with r16.round16_r1_hooks():
            raise RuntimeError("boom")
    except RuntimeError:
        pass
    assert fb.build_model is orig_build

    class _StubTokenizer:
        def encode(self, text):
            return type("Enc", (), {"ids": [1]})()

    torch.manual_seed(0)
    args = _args("rolejepa_final", 40, ["--steps", "2", "--batch", "4"])
    cfg = r16.config_from_args(args)
    examples = []
    for idx, n_steps in enumerate((2, 1, 2, 1)):
        ex_id = f"smoke-{idx}"
        ex = _example(
            ex_id, "arith" if n_steps == 2 else "date", n_steps,
            [[10, 2], [11, 2]][:n_steps])
        ex["outcome_topk"] = {
            "topk_ids": torch.arange(16).unsqueeze(0).unsqueeze(0).repeat(
                n_steps, 2, 1),
            "topk_logits": torch.zeros(n_steps, 2, 16),
            "result_lengths": torch.tensor(
                [2] * n_steps, dtype=torch.int32),
        }
        examples.append(ex)
    with r16.round16_r1_hooks():
        model, params, trainable, elapsed, parts, log = fb.train_model(
            "rolejepa_final", 40, cfg, examples, _StubTokenizer(),
            torch.device("cpu"), log_every=0)
    assert params == 1791872 and trainable == 1791872
    assert getattr(model, "jepa_target_mode") == "soft_outcome"
    for key in ("ce", "jepa", "sigreg"):
        assert key in parts and torch.isfinite(torch.tensor(parts[key]))
    assert "jepa_same" not in parts and "jepa_rollout" not in parts


def test_checkpoint_save_load_all_models_round16_and_legacy(tmp_path):
    for model_name in fb.MODELS:
        model, cfg = _model(seed=41, model=model_name)
        path = tmp_path / f"model_{model_name}.pt"
        r16.save_round16_checkpoint(model, model_name, 41, cfg, str(path))
        raw = torch.load(str(path), map_location="cpu", weights_only=False)
        assert raw["round"] == 16
        assert raw["scheme"] == "jepa_applied_round16_soft_outcome"
        assert raw["model"] == model_name and raw["seed"] == 41
        loaded, meta = r16.load_round16_checkpoint(
            str(path), torch.device("cpu"))
        assert meta["round"] == 16
        assert loaded.model_name == model_name
        for (k, v), (k2, v2) in zip(model.state_dict().items(),
                                   loaded.state_dict().items()):
            assert k == k2 and torch.equal(v, v2)
    # Legacy round=1 save_model_checkpoint with jepa_target=soft_outcome loads
    # through the Round16 wrapper (rebuilds via round16_build_model).
    model, cfg = _model(seed=41, model="rolejepa_final")
    legacy = tmp_path / "legacy_s41.pt"
    torch.save({"round": 1, "model": "rolejepa_final", "seed": 41,
                "config": cfg, "state_dict": model.state_dict()}, str(legacy))
    loaded, meta = r16.load_round16_checkpoint(
        str(legacy), torch.device("cpu"))
    assert meta["round"] == 1
    assert hasattr(loaded, "jepa_predictor")
    # Round15 outcome_rollout checkpoint is rejected fail-closed.
    bad = tmp_path / "round15.pt"
    torch.save({"round": 1, "model": "rolejepa_final", "seed": 35,
                "config": dict(cfg, jepa_target="outcome_rollout"),
                "state_dict": model.state_dict()}, str(bad))
    with pytest.raises(SystemExit):
        r16.load_round16_checkpoint(str(bad), torch.device("cpu"))
    bad2 = tmp_path / "wrong_round.pt"
    torch.save({"round": 15, "scheme": "jepa_applied_round16_soft_outcome",
                "model": "rolejepa_final", "seed": 41, "config": cfg,
                "state_dict": model.state_dict()}, str(bad2))
    with pytest.raises(SystemExit):
        r16.load_round16_checkpoint(str(bad2), torch.device("cpu"))


def test_main_runs_full_configured_steps_and_writes_valid_run_fields(
        tmp_path, monkeypatch):
    """Exercise main() with stubbed data/trainer/eval (CPU, tiny)."""
    model_path = tmp_path / "model_dense.pt"
    target_path = tmp_path / "teacher_outcome_topk_s40.pt"
    out_path = tmp_path / "run_rolece_dense_s40.json"
    fake_examples = _examples()

    class _StubTok:
        pass

    monkeypatch.setattr(r16.fb, "load_tokenizer", lambda data_dir: _StubTok())
    monkeypatch.setattr(
        r16.fb, "load_split_data",
        lambda data_dir, tokenizer, expected_source_shas=None: (
            {}, dict(r16.fb.SOURCE_SHAS_EXPECTED)))
    monkeypatch.setattr(
        r16.r14, "load_aug_manifest",
        lambda path: (
            {"canonical_sha256": "c" * 64, "rows_sha256": "d" * 64},
            r16.EXPECTED_AUG_MANIFEST_SHA))
    monkeypatch.setattr(
        r16.r14, "generate_raw_augmentation",
        lambda raw_splits, n_arith, n_date: {})
    monkeypatch.setattr(
        r16.r14, "verify_augmentation", lambda *a, **k: None)
    monkeypatch.setattr(
        r16.r14, "build_train_examples",
        lambda raw_splits, tokenizer, raw_aug: (
            [dict(ex) for ex in fake_examples], 2, 0))
    monkeypatch.setattr(r16.fb, "resolve_device",
                        lambda name: torch.device("cpu"))
    captured = {}

    def fake_train(model_name, seed, config, examples, tokenizer, device,
                   log_every=0):
        captured["steps"] = int(config["steps"])
        m = r16.round16_build_model(model_name, config)
        return (m, sum(p.numel() for p in m.parameters()),
                sum(p.numel() for p in m.parameters()), 0.1,
                {"ce": 0.1}, [{"step": int(config["steps"]),
                               "parts": {"ce": 0.1}}])

    monkeypatch.setattr(r16.fb, "train_model", fake_train)
    rc = r16.main([
        "--model", "rolece_dense", "--seed", "40", "--steps", "32000",
        "--device", "cpu", "--log-every", "250", "--eval-manifest", "",
        "--save-model", str(model_path),
        "--save-outcome-topk", str(target_path),
        "--out", str(out_path)])
    assert rc == 0 and captured["steps"] == 32000
    data = json.loads(out_path.read_text(encoding="utf-8"))
    assert data["round"] == 16
    assert data["scheme"] == "jepa_applied_round16_soft_outcome"
    assert data["steps_configured"] == 32000
    assert data["steps_completed"] == 32000
    assert data["jepa_target"] == "soft_outcome"
    assert data["outcome_topk"] == 16 and data["outcome_temperature"] == 1.0
    assert data["outcome_loss"] == "topk_soft_ce"
    assert data["params"] == 1725952
    assert data["saved_model_sha256"]
    assert data["saved_outcome_topk_sha256"]
    assert not data["teacher_outcome_topk_sha256"]
    meta = data["outcome_topk_meta"]
    assert meta["teacher_seed"] == 40
    assert meta["round"] == 16
    assert meta["teacher_checkpoint_sha256"] == data["saved_model_sha256"]
    assert meta["example_count"] == 2
    assert data["diagnostic"] is True and data["frozen_eval"] is False
    # Run JSON also passes the frozen driver's dense output guard (except
    # frozen_eval/split fields, which are tested separately via valid_run).


# ---------------------------------------------------------------------------
# Frozen Round16 / E12 package contracts
# ---------------------------------------------------------------------------

DATA = ROOT / "data"
E12_MANIFEST = ROOT / "research" / "jepa_applied_round16_eval_manifest.json"
E12_PROMPT_HASHES = (
    ROOT / "research" / "jepa_applied_round16_e12_prompt_hashes.json")
E11_PROMPT_HASHES = (
    ROOT / "research" / "jepa_applied_round15_e11_prompt_hashes.json")
PREREG = ROOT / "docs" / "JEPA_APPLIED_ROUND16_PREREG.md"


def _lf_sha(path):
    return hashlib.sha256(
        Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


@pytest.fixture(scope="module")
def r16_setup():
    manifest = json.loads(E12_MANIFEST.read_text(encoding="utf-8"))
    prompt_hashes = json.loads(E12_PROMPT_HASHES.read_text(encoding="utf-8"))
    verified = r16eval.verify_e12_manifest(manifest, DATA)
    return {"manifest": manifest, "prompt_hashes": prompt_hashes,
            "verified": verified}


def test_e12_manifest_file_shas_counts_audit_and_provenance(r16_setup):
    m = r16_setup["manifest"]
    assert _lf_sha(E12_MANIFEST) == r16eval.EXPECTED_E12_MANIFEST_SHA
    assert hashlib.sha256(E12_MANIFEST.read_bytes()).hexdigest() == \
        r16eval.EXPECTED_E12_MANIFEST_SHA
    assert r16agg.EXPECTED_MANIFEST_SHA == r16eval.EXPECTED_E12_MANIFEST_SHA
    assert r16agg.EXPECTED_EVAL_SHA == r16eval.EXPECTED_E12_CANONICAL_SHA
    assert m["canonical_eval_sha256"] == r16eval.EXPECTED_E12_CANONICAL_SHA
    assert m["eval_sha256"] == r16eval.EXPECTED_E12_CANONICAL_SHA
    assert m["round"] == 16
    assert m["name"] == "jepa_applied_round16_eval"
    assert m["split_version"] == "skills_v24_applied_candidate2_eval_v1"
    assert m["split_seed"] == 20261235
    assert m["seed"] == 20261235
    assert m["prereg"] == "docs/JEPA_APPLIED_ROUND16_PREREG.md"
    assert m["counts"]["arith_eval"] == 360
    assert m["counts"]["date_eval"] == 360
    assert m["counts"]["total"] == 720
    assert m["counts"]["arith_train"] == 1680
    assert m["counts"]["date_train"] == 1680
    assert m["counts"]["arith_source"] == 2400
    assert m["counts"]["date_source"] == 2400
    assert m["templates"]["arith_eval"] == {
        "a1": 46, "a2": 48, "a3": 46, "a4": 43,
        "a5": 44, "a6": 44, "a7": 45, "a8": 44}
    assert m["templates"]["date_eval"] == {
        "d1": 150, "d2": 152, "d3": 29, "d4": 29}
    for key, expected in r16agg.EXPECTED_INPUT_SHAS.items():
        assert m["input_shas"][key] == expected
    for i in range(1, 12):
        assert m["split_audit"][f"overlap_with_product_e{i}_eval"] == 0
        assert m["split_audit"][f"product_e{i}_eval_rows"] == 720
    assert m["split_audit"]["overlap_with_source_train_dev_eval"] == 0
    assert m["split_audit"]["overlap_with_round5_aug"] == 0
    assert m["split_audit"]["overlap_with_legacy_round5_eval"] == 0
    assert m["split_audit"]["internal_prompt_overlap"] == 0
    assert m["split_audit"]["internal_id_overlap"] == 0
    assert m["split_audit"]["unique_prompt_total"] == 720
    det = m["split_audit"]["deterministic"]
    assert det == {"checked": 720, "deterministic_handled": 0,
                   "route_mismatches": 0, "ok": True}
    assert r16_setup["verified"]["overlap"]["product_e11"] == 0
    assert r16_setup["verified"]["e12_manifest_verified"] is True
    assert r16_setup["verified"]["overlap"]["product_e10"] == 0
    ref = m["provenance"]["e11_prompt_hashes_reference"]
    assert ref["path"] == "research/jepa_applied_round15_e11_prompt_hashes.json"
    assert ref["sha256"] == r16eval.E11_PROMPT_HASHES_SHA
    assert ref["source_manifest_sha256"] == r16eval.E11_SOURCE_MANIFEST_SHA
    assert ref["e11_canonical_sha256"] == r16eval.E11_CANONICAL_SHA


def test_prereg_pins_cover_frozen_files_and_match_bytes():
    assert PREREG.is_file(), "missing frozen Round16 prereg"
    text = PREREG.read_text(encoding="utf-8")
    pins = dict(re.findall(
        r"- `([^`]+)`:\s*`([0-9a-f]{64})`", text))
    required = (
        "research/jepa_applied_round16_eval.py",
        "research/jepa_applied_round16_skill_fallback.py",
        "research/jepa_applied_round16_aggregate.py",
        "research/jepa_applied_round16_driver.py",
        "research/jepa_applied_round16_bundle.py",
        "research/jepa_applied_round16_eval_manifest.json",
        "research/jepa_applied_round16_e12_prompt_hashes.json",
        "tests/test_jepa_applied_round16_contracts.py",
    )
    for rel in required:
        assert rel in pins, f"prereg missing pin for {rel}"
        assert _lf_sha(ROOT / rel) == pins[rel], \
            f"prereg pin mismatch for {rel}"
    assert pins["research/jepa_applied_round16_eval_manifest.json"] == \
        r16eval.EXPECTED_E12_MANIFEST_SHA
    assert pins["research/jepa_applied_round16_e12_prompt_hashes.json"] == \
        r16eval.E12_PROMPT_HASHES_SHA
    # Frozen Round14 files and copied Round15 E11 reference remain byte-equal.
    frozen_pins = {
        "research/jepa_applied_round14_eval.py":
            "842a092624e6ba2914709dfd26324a6b384be44f8ff8fdac752e4a736fb54767",
        "research/jepa_applied_round14_skill_fallback.py":
            "a1f2944cb88106cd16b7de301f350832a54e0dcfec0fe65e370779cf25926bff",
        "research/jepa_applied_round14_aggregate.py":
            "0feada33fe3fc9a57975fdf9903d978edfabe0f1619d1cd347eb47e882236169",
        "research/jepa_applied_round14_eval_manifest.json":
            "2769ebb6aa0973e7bccba70cd6a490f179f69c48cb8925988e1f85a5c51295d5",
        "research/jepa_applied_round14_e10_prompt_hashes.json":
            "8451fb126853bc6499e28e3b8d4108dbfd5190c43b4172dfd12a362376448d7d",
        "research/jepa_applied_round15_e11_prompt_hashes.json":
            "6e55af2ffc337835d4efc33bce277688d9376410b5e6e7b0743b678e8eebedfa",
        "research/jepa_applied_round15_eval_manifest.json":
            "6433b5e445c8335ed996d9769fee8294f6d9c38914cde6e82b8c34c261840e1e",
    }
    for rel, want in frozen_pins.items():
        assert _lf_sha(ROOT / rel) == want, f"frozen file changed: {rel}"


def test_prompt_hash_references_e11_and_e12(r16_setup):
    m = r16_setup["manifest"]
    ph = r16_setup["prompt_hashes"]
    assert _lf_sha(E11_PROMPT_HASHES) == r16eval.E11_PROMPT_HASHES_SHA
    assert _lf_sha(E12_PROMPT_HASHES) == r16eval.E12_PROMPT_HASHES_SHA
    assert len(ph["families"]["arith"]) == 360
    assert len(set(ph["families"]["arith"])) == 360
    assert len(ph["families"]["date"]) == 360
    assert len(set(ph["families"]["date"])) == 360
    assert not (set(ph["families"]["arith"]) &
                set(ph["families"]["date"]))
    assert set(ph) == {
        "e12_canonical_sha256", "families", "source_manifest",
        "source_manifest_sha256"}
    assert ph["source_manifest"] == r16eval.E12_MANIFEST_REL
    assert ph["source_manifest_sha256"] == \
        r16eval.EXPECTED_E12_MANIFEST_SHA
    assert ph["e12_canonical_sha256"] == r16eval.EXPECTED_E12_CANONICAL_SHA
    e11 = json.loads(E11_PROMPT_HASHES.read_text(encoding="utf-8"))
    assert e11["source_manifest"] == (
        "research/jepa_applied_round15_eval_manifest.json")
    assert e11["source_manifest_sha256"] == r16eval.E11_SOURCE_MANIFEST_SHA
    assert e11["e11_canonical_sha256"] == r16eval.E11_CANONICAL_SHA
    e12_hashes = (set(ph["families"]["arith"]) |
                  set(ph["families"]["date"]))
    e11_hashes = (set(e11["families"]["arith"]) |
                  set(e11["families"]["date"]))
    assert len(e12_hashes & e11_hashes) == 0
    assert len(e12_hashes) == 720 and len(e11_hashes) == 720
    helpers = m["provenance"]["helper_file_shas"]
    assert helpers["research/jepa_applied_round15_e11_prompt_hashes.json"] == \
        r16eval.E11_PROMPT_HASHES_SHA
    assert helpers["research/jepa_applied_round15_eval_manifest.json"] == \
        r16eval.E11_SOURCE_MANIFEST_SHA


def test_e12_generator_deterministic_regeneration_and_zero_overlap():
    regen, meta = r16eval.build_e12_manifest(DATA)
    assert regen["canonical_eval_sha256"] == \
        r16eval.EXPECTED_E12_CANONICAL_SHA
    assert r16eval.serialize_manifest(regen) == E12_MANIFEST.read_bytes()
    for key, want in meta["overlap"].items():
        assert want == 0, f"E12 overlap {key}={want}"
    assert meta["overlap"]["product_e11"] == 0
    assert meta["deterministic"]["ok"] is True
    assert meta["deterministic"]["checked"] == 720
    assert meta["counts"]["total"] == 720
    payload = r16eval.build_e12_prompt_hashes(
        regen, r16eval.EXPECTED_E12_MANIFEST_SHA)
    assert r16eval.serialize_prompt_hashes(payload) == \
        E12_PROMPT_HASHES.read_bytes()


def test_e12_exact_family_counts_and_uniqueness(r16_setup):
    m = r16_setup["manifest"]
    arith = m["rows"]["arith"]
    date = m["rows"]["date"]
    assert len(arith) == 360 and len(date) == 360
    ids = [r["id"] for r in arith + date]
    prompts = [r["prompt"] for r in arith + date]
    assert len(ids) == len(set(ids)) == 720
    assert len(prompts) == len(set(prompts)) == 720
    assert all(r["skill"] == "arith" for r in arith)
    assert all(r["skill"] == "date" for r in date)
    assert all(r["split"] == "applied_round16_eval" for r in arith + date)
    assert all(r["id"].startswith("applied-round16-eval-")
               for r in arith + date)


def test_e12_audit_rejects_duplicates_and_manifest_tamper_fails_closed(
        r16_setup):
    m = r16_setup["manifest"]
    bad = copy.deepcopy(m)
    bad["rows"]["arith"][0]["prompt"] = bad["rows"]["arith"][1]["prompt"]
    with pytest.raises(ValueError):
        r16eval.verify_e12_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["rows"]["arith"] = bad["rows"]["arith"][:-1]
    with pytest.raises(ValueError):
        r16eval.verify_e12_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["canonical_eval_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        r16eval.verify_e12_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["rows_sha256"] = {"arith": "0" * 64, "date": "0" * 64}
    with pytest.raises(ValueError):
        r16eval.verify_e12_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["split_version"] = "skills_v24_applied_round15_eval_v1"
    with pytest.raises(ValueError):
        r16eval.verify_e12_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["split_seed"] = 20261234
    with pytest.raises(ValueError):
        r16eval.verify_e12_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["split_audit"]["overlap_with_product_e11_eval"] = 1
    with pytest.raises(ValueError):
        r16eval.verify_e12_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["split_audit"]["deterministic"]["deterministic_handled"] = 1
    with pytest.raises(ValueError):
        r16eval.verify_e12_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["provenance"]["e11_prompt_hashes_reference"]["sha256"] = "0" * 64
    with pytest.raises(ValueError):
        r16eval.verify_e12_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["input_shas"]["tokenizer"] = "0" * 64
    with pytest.raises(ValueError):
        r16eval.verify_e12_manifest(bad, DATA)
    bad = copy.deepcopy(m)
    bad["round"] = 15
    with pytest.raises(ValueError):
        r16eval.verify_e12_manifest(bad, DATA)


def test_trainer_e12_loader_matches_manifest_canonical_sha(tmp_path):
    tokenizer = fb.load_tokenizer(DATA)
    parser = r16.build_parser()
    args = parser.parse_args(["--model", "rolejepa_final", "--seed", "40"])
    assert Path(args.eval_manifest) == r16eval.E12_MANIFEST_PATH
    (manifest, manifest_sha, split_version, split_seed, eval_sha,
     eval_examples) = r16._load_optional_eval_examples(args, tokenizer)
    assert manifest_sha == r16eval.EXPECTED_E12_MANIFEST_SHA
    assert eval_sha == r16eval.EXPECTED_E12_CANONICAL_SHA
    assert split_version == "skills_v24_applied_candidate2_eval_v1"
    assert split_seed == 20261235
    assert manifest["name"] == "jepa_applied_round16_eval"
    assert len(eval_examples) == 720
    expected = r16eval.prepare_e12_examples(manifest["rows"], tokenizer)
    recomputed = r16eval.canonical_eval_sha(
        expected, split_version=split_version, seed=split_seed)
    assert recomputed == eval_sha == r16eval.EXPECTED_E12_CANONICAL_SHA
    diag = parser.parse_args([
        "--model", "rolejepa_final", "--seed", "40",
        "--eval-manifest", ""])
    assert diag.eval_manifest == ""
    bad_path = tmp_path / "tampered_e12_manifest.json"
    bad = json.loads(E12_MANIFEST.read_text(encoding="utf-8"))
    bad["name"] = "tampered"
    bad_path.write_bytes(
        (json.dumps(bad, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    bad_args = parser.parse_args([
        "--model", "rolejepa_final", "--seed", "40",
        "--eval-manifest", str(bad_path)])
    with pytest.raises(SystemExit):
        r16._load_optional_eval_examples(bad_args, tokenizer)


def test_round16_frozen_config_params_match_aggregate_assumptions():
    assert r16agg.EXPECTED_PARAMS == {
        "rolece_dense": 1725952,
        "rolejepa_final": 1791872,
        "rolece_final": 1725952,
        "tokenlm": 1330304,
    }
    for model in fb.MODELS:
        cfg = r16.config_from_args(_args(model, 40))
        for key, want in r16agg.EXPECTED_CONFIG.items():
            assert cfg[key] == want
        assert "jepa_aux_nonfinal_weight" not in cfg
        assert "jepa_rollout_weight" not in cfg
        assert cfg["jepa_target"] == "soft_outcome"
        assert cfg["outcome_topk"] == 16
        assert cfg["outcome_temperature"] == 1.0
        assert cfg["outcome_loss"] == "topk_soft_ce"
        cm, _ = _model(40, model)
        assert sum(p.numel() for p in cm.parameters()) == \
            r16agg.EXPECTED_PARAMS[model]
    cfg = r16.config_from_args(_args("rolejepa_final", 40))
    model = r16.round16_build_model("rolejepa_final", cfg)
    breakdown = fb.param_breakdown(model)["trainable"]
    assert breakdown["jepa_predictor"] == 65920
    assert set(k for k in breakdown if k.startswith("jepa_")) == {
        "jepa_predictor"}
    assert not hasattr(model, "jepa_rollout")
    assert len(model.jepa_predictor) == 3


def test_aggregate_verify_manifest_self_test_and_help(capsys, tmp_path):
    manifest, problems = r16agg.verify_manifest(E12_MANIFEST)
    assert problems == []
    assert manifest is not None and manifest["round"] == 16
    bad_path = tmp_path / "bad_manifest.json"
    bad = copy.deepcopy(manifest)
    bad["round"] = 15
    bad_path.write_text(json.dumps(bad), encoding="utf-8")
    _, problems = r16agg.verify_manifest(bad_path)
    assert problems
    assert r16agg.main(["--self-test"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["self_test"] == "ok"
    assert report["cases"]["pass"]["outcome"] == "PASS"
    assert report["cases"]["partial_g3"]["outcome"] == "PARTIAL"
    assert report["cases"]["combined_only_no_go"]["outcome"] == "NO-GO"
    assert report["cases"]["ceiling_no_go"]["outcome"] == "NO-GO"
    with pytest.raises(SystemExit) as exc:
        r16agg.main(["--help"])
    assert exc.value.code == 0


def test_seeds_40_44_models_and_aggregate_run_guards():
    assert tuple(r16agg.SEEDS) == (40, 41, 42, 43, 44)
    assert tuple(r16agg.MODELS) == (
        "rolejepa_final", "rolece_final", "rolece_dense", "tokenlm")
    try:
        rc = r16.main([])
        assert rc != 0
    except (SystemExit, ValueError):
        pass
    with pytest.raises(SystemExit):
        r16agg.main([])


def test_aggregate_strict_two_family_g2_ceiling_and_outcomes():
    gates, outcome, details = r16agg.compute_gates({
        "models": r16agg.summarize_runs(r16agg._synthetic_runs(
            (0.60, 0.60), (0.45, 0.45)))})
    assert gates == {"G0": True, "G1": True, "G2": True, "G3": True,
                     "G4": True}
    assert outcome == "PASS"
    assert details["G2"]["round16_strict"] is True
    # Combined-only win fails strict G2.
    gates, outcome, details = r16agg.compute_gates({
        "models": r16agg.summarize_runs(r16agg._synthetic_runs(
            (0.65, 0.70), (0.65, 0.50)))})
    assert gates["G2"] is False and outcome == "NO-GO"
    assert details["G2"]["each_family_rule"] is False
    assert details["G2"]["combined_rule"] is True
    # Date passes but arith fails -> NO-GO.
    gates, outcome, _ = r16agg.compute_gates({
        "models": r16agg.summarize_runs(r16agg._synthetic_runs(
            (0.55, 0.70), (0.50, 0.50)))})
    assert gates["G2"] is False and outcome == "NO-GO"
    # Ceiling rule: rolece_final >= .90 on a family -> G2 false.
    gates, outcome, details = r16agg.compute_gates({
        "models": r16agg.summarize_runs(r16agg._synthetic_runs(
            (1.00, 1.00), (0.90, 0.90)))})
    assert gates["G2"] is False and outcome == "NO-GO"
    assert details["G2"]["ceiling_triggered"] is True
    assert details["ceiling_rule"]["triggered"] is True
    assert details["G2"]["each_family_rule"] is True
    # PARTIAL via G3 failure (tokenlm too close).
    gates, outcome, _ = r16agg.compute_gates({
        "models": r16agg.summarize_runs(r16agg._synthetic_runs(
            (0.60, 0.60), (0.45, 0.45), tokenlm_rates=(0.55, 0.55)))})
    assert gates["G0"] and gates["G1"] and gates["G2"]
    assert not gates["G3"] and gates["G4"] and outcome == "PARTIAL"
    # PARTIAL via G4 failure (collapse effective_rank < 3.0).
    gates, outcome, _ = r16agg.compute_gates({
        "models": r16agg.summarize_runs(r16agg._synthetic_runs(
            (0.60, 0.60), (0.45, 0.45),
            collapse={"effective_rank": 2.0, "energy_fraction": 0.9,
                      "mean_cosine": 0.1}))})
    assert gates["G0"] and gates["G1"] and gates["G2"] and gates["G3"]
    assert not gates["G4"] and outcome == "PARTIAL"
    # NO-GO: dense anchor G1 fails.
    gates, outcome, _ = r16agg.compute_gates({
        "models": r16agg.summarize_runs(r16agg._synthetic_runs(
            (0.60, 0.60), (0.45, 0.45), dense_rates=(0.49, 0.55)))})
    assert not gates["G1"] and outcome == "NO-GO"
    # NO-GO: G0 integrity false even if metric gates hold.
    gates, outcome, _ = r16agg.compute_gates({
        "models": r16agg.summarize_runs(r16agg._synthetic_runs(
            (0.60, 0.60), (0.45, 0.45))),
        "integrity_ok": False,
    })
    assert not gates["G0"] and outcome == "NO-GO"


def _synthetic_bucket(family, exact_count, total=360):
    quotas = r16agg.EVAL_TEMPLATE_COUNTS[family]
    rows = []
    by_template = {}
    passed_left = int(exact_count)
    idx = 0
    for tpl in sorted(quotas):
        quota = int(quotas[tpl])
        passed = max(0, min(quota, passed_left))
        passed_left -= passed
        for _ in range(quota):
            rows.append({
                "id": f"{family}-{idx:04d}", "template": tpl,
                "passed": idx < exact_count, "extracted": True,
            })
            idx += 1
        by_template[tpl] = {
            "total": quota, "exact": passed,
            "exact_rate": round(passed / quota, 4),
            "extracted": quota, "extraction_rate": 1.0,
        }
    return {
        "exact": int(exact_count), "total": int(total),
        "exact_rate": round(exact_count / total, 4),
        "extracted": int(total), "extraction_rate": 1.0,
        "verifier_pass": int(total), "verifier_pass_rate": 1.0,
        "by_template": by_template, "rows": rows,
    }


def _valid_run(model, seed, exact_arith=180, exact_date=180):
    params = r16agg.EXPECTED_PARAMS[model]
    breakdown = {"trainable": {"shared": params}, "frozen": {}}
    parts = {"ce": 0.01}
    if model == "rolejepa_final":
        breakdown["trainable"] = {
            "shared": 1725952, "jepa_predictor": 65920}
        parts = {"ce": 0.01, "jepa": 0.02, "sigreg": 0.008}
    dense_model_sha = hashlib.sha256(
        f"model-rolece_dense-{seed}".encode()).hexdigest()
    model_sha = hashlib.sha256(
        f"model-{model}-{seed}".encode()).hexdigest()
    target_sha = hashlib.sha256(f"target-{seed}".encode()).hexdigest()
    meta = dict(r16agg._expected_outcome_topk_meta(seed))
    meta["teacher_checkpoint_sha256"] = dense_model_sha
    saved_topk = loaded_topk = ""
    saved_model_sha = model_sha
    run_meta = None
    if model == "rolece_dense":
        saved_topk = target_sha
        saved_model_sha = dense_model_sha
        run_meta = meta
    elif model == "rolejepa_final":
        loaded_topk = target_sha
        run_meta = meta
    return {
        "round": 16,
        "scheme": "jepa_applied_round16_soft_outcome",
        "model": model,
        "seed": int(seed),
        **r16agg.EXPECTED_CONFIG,
        "diagnostic": False,
        "frozen_eval": True,
        "eval_split": "eval",
        "split_version": r16agg.EXPECTED_SPLIT_VERSION,
        "split_seed": r16agg.EXPECTED_SPLIT_SEED,
        "eval_sha256": r16agg.EXPECTED_EVAL_SHA,
        "eval_canonical_sha256": r16agg.EXPECTED_EVAL_SHA,
        "eval_manifest": r16agg.EXPECTED_MANIFEST_REL,
        "eval_manifest_sha256": r16agg.EXPECTED_MANIFEST_SHA,
        "input_shas": dict(r16agg.EXPECTED_INPUT_SHAS),
        "tokenizer_sha256": r16agg.EXPECTED_INPUT_SHAS["tokenizer"],
        "params": params,
        "trainable": params,
        "param_breakdown": breakdown,
        "device": "cpu",
        "load_seconds": 1.0,
        "seconds": 10.0,
        "steps_configured": 32000,
        "steps_completed": 32000,
        "outcome_topk_meta": run_meta,
        "saved_outcome_topk_sha256": saved_topk,
        "teacher_outcome_topk_sha256": loaded_topk,
        "saved_model_sha256": saved_model_sha,
        "train_log": [],
        "last_loss_parts": parts,
        "augmentation": {
            "version": r16agg.AUG_VERSION,
            "manifest_sha256": r16agg.EXPECTED_AUG_MANIFEST_SHA,
            "canonical_sha256": r16agg.EXPECTED_AUG_CANONICAL_SHA,
            "rows_sha256": dict(r16agg.EXPECTED_AUG_ROWS_SHA),
            **r16agg.EXPECTED_AUG_COUNTS,
            "date_template_rows": dict(
                r16agg.EXPECTED_AUG_DATE_TEMPLATE_ROWS),
        },
        "families": {
            "arith": _synthetic_bucket("arith", exact_arith),
            "date": _synthetic_bucket("date", exact_date),
        },
        "collapse": None if model == "tokenlm" else {
            "effective_rank": 10.0, "energy_fraction": 0.9,
            "mean_cosine": 0.1},
    }


def _write_valid_runs(artifacts):
    artifacts = Path(artifacts)
    artifacts.mkdir(parents=True, exist_ok=True)
    exact = {
        "rolejepa_final": 240,
        "rolece_final": 120,
        "rolece_dense": 200,
        "tokenlm": 20,
    }
    for model in r16agg.MODELS:
        for seed in r16agg.SEEDS:
            payload = _valid_run(
                model, seed, exact_arith=exact[model], exact_date=exact[model])
            (artifacts / f"run_{model}_s{seed}.json").write_text(
                json.dumps(payload), encoding="utf-8")
    return artifacts


def test_load_runs_accepts_valid_bundle_and_rejects_provenance_failures(
        tmp_path):
    artifacts = _write_valid_runs(tmp_path / "artifacts")
    runs, problems = r16agg.load_runs(artifacts)
    assert problems == []
    assert set(runs) == set(r16agg.MODELS)
    assert all(set(runs[m]) == set(r16agg.SEEDS)
               for m in r16agg.MODELS)

    def assert_rejected(model, seed, mutate):
        path = artifacts / f"run_{model}_s{seed}.json"
        original = path.read_text(encoding="utf-8")
        data = json.loads(original)
        mutate(data)
        path.write_text(json.dumps(data), encoding="utf-8")
        try:
            _, probs = r16agg.load_runs(artifacts)
        finally:
            path.write_text(original, encoding="utf-8")
        assert probs, f"mutation should be rejected for {model} s{seed}"

    # Dense must save target SHA/meta; must load none; ckpt sha must match.
    assert_rejected("rolece_dense", 40, lambda r: r.update(
        saved_outcome_topk_sha256=""))
    assert_rejected("rolece_dense", 40, lambda r: r.update(
        teacher_outcome_topk_sha256="a" * 64))
    assert_rejected("rolece_dense", 40, lambda r: r.update(
        saved_outcome_topk_sha256="a" * 64))
    assert_rejected("rolece_dense", 40, lambda r: r["outcome_topk_meta"].update(
        teacher_checkpoint_sha256="a" * 64))
    assert_rejected("rolece_dense", 40, lambda r: r["outcome_topk_meta"].update(
        teacher_seed=41))
    assert_rejected("rolece_dense", 40, lambda r: r["outcome_topk_meta"].update(
        topk=32))
    assert_rejected("rolece_dense", 40, lambda r: r["outcome_topk_meta"].update(
        temperature=2.0))
    assert_rejected("rolece_dense", 40, lambda r: r["outcome_topk_meta"].update(
        split_version="skills_v24_applied_candidate2_eval_v1"))
    assert_rejected("rolece_dense", 40, lambda r: r.update(
        outcome_topk_meta=None))
    # Student must consume exact dense target SHA/meta; must save none.
    assert_rejected("rolejepa_final", 40, lambda r: r.update(
        teacher_outcome_topk_sha256="0" * 64))
    assert_rejected("rolejepa_final", 40, lambda r: r.update(
        teacher_outcome_topk_sha256=""))
    assert_rejected("rolejepa_final", 40, lambda r: r.update(
        saved_outcome_topk_sha256="a" * 64))
    assert_rejected("rolejepa_final", 40, lambda r: r["outcome_topk_meta"].update(
        teacher_checkpoint_sha256=""))
    assert_rejected("rolejepa_final", 40, lambda r: r["outcome_topk_meta"].update(
        teacher_seed=41))
    assert_rejected("rolejepa_final", 40, lambda r: r.update(
        outcome_topk_meta=None))
    # Controls consume/save no targets/meta.
    for model, seed in (("rolece_final", 41), ("tokenlm", 42)):
        assert_rejected(model, seed, lambda r: r.update(
            saved_outcome_topk_sha256="a" * 64))
        assert_rejected(model, seed, lambda r: r.update(
            teacher_outcome_topk_sha256="a" * 64))
        assert_rejected(model, seed, lambda r: r.update(
            outcome_topk_meta={"x": 1}))
    # Cross-run target mismatch between dense and student.
    dense_path = artifacts / "run_rolece_dense_s40.json"
    jepa_path = artifacts / "run_rolejepa_final_s40.json"
    dense_orig = dense_path.read_text(encoding="utf-8")
    jepa_orig = jepa_path.read_text(encoding="utf-8")
    dd = json.loads(dense_orig)
    jd = json.loads(jepa_orig)
    jd["teacher_outcome_topk_sha256"] = "f" * 64
    dense_path.write_text(json.dumps(dd), encoding="utf-8")
    jepa_path.write_text(json.dumps(jd), encoding="utf-8")
    try:
        _, probs = r16agg.load_runs(artifacts)
    finally:
        dense_path.write_text(dense_orig, encoding="utf-8")
        jepa_path.write_text(jepa_orig, encoding="utf-8")
    assert any("teacher outcome top-k sha mismatch" in p for p in probs)
    # Config/steps/round/scheme/params/loss-part rejections.
    assert_rejected("rolejepa_final", 40, lambda r: r.update(
        steps_completed=31999))
    assert_rejected("rolejepa_final", 40, lambda r: r.update(
        steps_configured=16000))
    assert_rejected("rolejepa_final", 40, lambda r: r.update(round=15))
    assert_rejected("rolejepa_final", 40, lambda r: r.update(
        scheme="jepa_applied_round15_olr"))
    assert_rejected("rolejepa_final", 40, lambda r: r.update(
        jepa_target="outcome_rollout"))
    assert_rejected("rolejepa_final", 40, lambda r: r.update(
        jepa_weight=3.0))
    assert_rejected("rolejepa_final", 40, lambda r: r.update(
        sigreg_weight=0.2))
    assert_rejected("rolejepa_final", 40, lambda r: r.update(
        outcome_topk=8))
    assert_rejected("rolejepa_final", 40, lambda r: r.update(
        outcome_temperature=2.0))
    assert_rejected("rolejepa_final", 40, lambda r: r.update(
        outcome_loss="hard_ce"))
    assert_rejected("rolejepa_final", 40, lambda r: r.update(
        params=1858560, trainable=1858560))
    assert_rejected("rolejepa_final", 40, lambda r: r.update(
        diagnostic=True))
    assert_rejected("rolejepa_final", 40, lambda r: r.update(
        frozen_eval=False))
    assert_rejected("rolejepa_final", 40, lambda r: r.update(
        jepa_predictor_residual=True))
    assert_rejected("rolejepa_final", 40, lambda r: r["param_breakdown"][
        "trainable"].pop("jepa_predictor"))
    assert_rejected("rolejepa_final", 40, lambda r: r["param_breakdown"][
        "trainable"].update({"jepa_rollout.0.weight": 32768}))
    assert_rejected("rolejepa_final", 40, lambda r: r.update(
        last_loss_parts={"ce": 0.01}))
    assert_rejected("rolejepa_final", 40, lambda r: r.update(
        last_loss_parts={"ce": 0.01, "jepa": 0.02, "sigreg": 0.008,
                         "jepa_same": 0.01}))
    assert_rejected("rolece_final", 40, lambda r: r["param_breakdown"][
        "trainable"].update({"jepa_predictor": 65920}))
    assert_rejected("rolece_final", 40, lambda r: r.update(round=14))
    missing_runs, missing_probs = r16agg.load_runs(
        tmp_path / "does_not_exist")
    assert missing_probs and all(not v for v in missing_runs.values())


def test_aggregate_end_to_end_runner_on_synthetic_bundle(tmp_path):
    artifacts = _write_valid_runs(tmp_path / "artifacts")
    out = tmp_path / "summary.json"
    rc = r16agg.main([
        "--artifacts", str(artifacts), "--out", str(out),
        "--manifest", str(E12_MANIFEST), "--data-dir", str(DATA)])
    assert rc == 0
    summary = json.loads(out.read_text(encoding="utf-8"))
    assert summary["round"] == 16
    assert summary["integrity_ok"] is True
    assert summary["problems"] == []
    assert summary["outcome"] == "PASS"
    assert summary["round16_strict_g2"] is True
    assert summary["manifest_sha256"] == r16eval.EXPECTED_E12_MANIFEST_SHA
    assert summary["eval_sha256"] == r16eval.EXPECTED_E12_CANONICAL_SHA


def test_driver_commands_new_flags_only_order_and_valid_run(tmp_path):
    assert r16drv.SEEDS == (40, 41, 42, 43, 44)
    assert r16drv.ORDER == ("rolece_dense", "rolejepa_final",
                            "rolece_final", "tokenlm")
    old_flags = ("--teacher-latents", "--save-train-latents",
                 "--save-outcome-latents", "--teacher-outcome-latents",
                 "--jepa-rollout-weight", "--jepa-rollout-target")
    wt = Path("/workspace/jepar16")
    for seed in r16drv.SEEDS:
        dense = r16drv.build_cmd("rolece_dense", seed, wt)
        jepa = r16drv.build_cmd("rolejepa_final", seed, wt)
        ce = r16drv.build_cmd("rolece_final", seed, wt)
        tok = r16drv.build_cmd("tokenlm", seed, wt)
        for cmd in (dense, jepa, ce, tok):
            assert "--eval-manifest" in cmd and "--out" in cmd
            assert "--steps" in cmd and cmd[cmd.index("--steps") + 1] == "32000"
            assert "--batch" in cmd and cmd[cmd.index("--batch") + 1] == "64"
            assert "--device" in cmd and cmd[cmd.index("--device") + 1] == "cuda"
            assert "--outcome-topk" in cmd and \
                cmd[cmd.index("--outcome-topk") + 1] == "16"
            assert "--outcome-temperature" in cmd and \
                cmd[cmd.index("--outcome-temperature") + 1] == "1.0"
            assert "--jepa-target" in cmd and \
                cmd[cmd.index("--jepa-target") + 1] == "soft_outcome"
            assert any(arg.endswith("jepa_applied_round16_eval_manifest.json")
                       for arg in cmd)
            assert any(arg.endswith("jepa_applied_round5_aug_manifest.json")
                       for arg in cmd)
            assert not any(flag in cmd for flag in old_flags)
        target = str(wt / "artifacts" / f"teacher_outcome_topk_s{seed}.pt")
        assert dense[dense.index("--save-outcome-topk") + 1] == target
        assert jepa[jepa.index("--teacher-outcome-topk") + 1] == target
        assert "--teacher-outcome-topk" not in dense
        assert "--save-outcome-topk" not in jepa
        assert "--save-outcome-topk" not in ce + tok
        assert "--teacher-outcome-topk" not in ce + tok
    # valid_run accepts synthetic valid dense/student/control JSONs.
    art = tmp_path / "artifacts"
    for model in r16drv.ORDER:
        payload = _valid_run(model, 40)
        path = art / f"run_{model}_s40.json"
        art.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload), encoding="utf-8")
        assert r16drv.valid_run(path, model, 40) is True
    # valid_run rejects incomplete/diagnostic/missing-target runs.
    bad = copy.deepcopy(_valid_run("rolejepa_final", 40))
    bad["steps_completed"] = 31999
    p = tmp_path / "bad.json"
    p.write_text(json.dumps(bad), encoding="utf-8")
    assert r16drv.valid_run(p, "rolejepa_final", 40) is False
    bad = copy.deepcopy(_valid_run("rolece_dense", 40))
    bad["outcome_topk_meta"]["teacher_checkpoint_sha256"] = "c" * 64
    p.write_text(json.dumps(bad), encoding="utf-8")
    assert r16drv.valid_run(p, "rolece_dense", 40) is False
    # Driver rejects bad seed/model.
    with pytest.raises(ValueError):
        r16drv.build_cmd("rolece_dense", 39, wt)
    with pytest.raises(ValueError):
        r16drv.build_cmd("unknown", 40, wt)


def test_bundle_builder_writes_pinned_driver_scripts(tmp_path):
    out = tmp_path / "bundle"
    info = r16bundle.write_driver_bundle(out, root=ROOT)
    assert info["files"] == ["check_env.py", "run_round16.py",
                             "start_round16.sh", "status_round16.py"]
    pins = r16bundle.frozen_pins(ROOT)
    assert info["pins"] == pins
    for name in ("jepa_applied_round16_skill_fallback.py",
                 "jepa_applied_round16_eval.py",
                 "jepa_applied_round16_aggregate.py",
                 "jepa_applied_round16_driver.py",
                 "jepa_applied_round16_eval_manifest.json",
                 "jepa_applied_round16_e12_prompt_hashes.json"):
        assert name in pins
    run_text = (out / "run_round16.py").read_text(encoding="utf-8")
    assert "SEEDS = (40, 41, 42, 43, 44)" in run_text
    assert "--save-outcome-topk" in run_text
    assert "--teacher-outcome-topk" in run_text
    assert "--teacher-latents" not in run_text
    assert "--jepa-rollout-weight" not in run_text
    assert "--eval-manifest" in run_text and "--out" in run_text
    check_text = (out / "check_env.py").read_text(encoding="utf-8")
    assert "tokenizers" in check_text and "cuda" in check_text
    assert pins["jepa_applied_round16_eval_manifest.json"] in check_text
    start = (out / "start_round16.sh").read_text(encoding="utf-8")
    assert "run_round16.py" in start and "/workspace/jepar16" in start
    status = (out / "status_round16.py").read_text(encoding="utf-8")
    assert "outcome_targets" in status
    for name in info["files"]:
        if name.endswith(".py"):
            compile((out / name).read_text(encoding="utf-8"), name, "exec")


def test_prereg_protocol_terms_consumed_evals_and_prediction_range():
    text = PREREG.read_text(encoding="utf-8")
    low = text.lower()
    assert "E12" in text and "E11" in text and "E10" in text
    assert "consumed" in low
    assert "20261235" in text
    assert "skills_v24_applied_candidate2_eval_v1" in text
    assert "40, 41, 42, 43, 44" in text
    assert "soft_outcome" in text
    assert "outcome_topk" in text and "outcome_temperature" in text
    assert "outcome_loss" in text and "topk_soft_ce" in text
    assert "K=16" in text and "tau=1.0" in text
    assert "1,791,872" in text
    assert "65,920" in text
    assert "--save-outcome-topk" in text
    assert "--teacher-outcome-topk" in text
    assert "--eval-manifest" in text and "--out" in text
    assert "20 runs" in text
    assert "2.5 pod-hours" in text
    assert "tokenizers==0.23.3" in text
    assert "$0.75" in text
    assert "docs/JEPA_APPLIED_ROUND16.md" in text
    assert "G0" in text and "G1" in text and "G2" in text
    assert "G3" in text and "G4" in text
    assert "PASS" in text and "PARTIAL" in text and "NO-GO" in text
    assert r16eval.EXPECTED_E12_MANIFEST_SHA in text
    assert r16eval.EXPECTED_E12_CANONICAL_SHA in text
    assert r16eval.E12_PROMPT_HASHES_SHA in text
    assert "+.10" in text and "+.17" in text and "+.13" in text
    assert "+.14" in text and "+.20" in text
    assert "41.45" in text and "207" in text and "20.57" in text
    assert "results are pending" in low or "pending" in low
    assert "no capability" in low or "no product" in low
    assert "ceiling" in low and "0.90" in text


def test_round16_sources_only_reference_existing_eval_attributes():
    sources = (
        ROOT / "research" / "jepa_applied_round16_skill_fallback.py",
        ROOT / "research" / "jepa_applied_round16_aggregate.py",
        ROOT / "research" / "jepa_applied_round16_driver.py",
    )
    missing = []
    for path in sources:
        src = path.read_text(encoding="utf-8")
        assert "verify_e11_manifest" not in src
        assert "prepare_e11_examples" not in src
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if (isinstance(node, ast.Attribute)
                    and isinstance(node.value, ast.Name)
                    and node.value.id == "r16eval"
                    and not hasattr(r16eval, node.attr)):
                missing.append(f"{path.name}:{node.lineno}: r16eval.{node.attr}")
    assert not missing, f"stale r16eval attribute references: {missing}"
    assert callable(getattr(r16eval, "verify_e12_manifest", None))
    assert "verify_e12_manifest" in sources[0].read_text(encoding="utf-8")
    assert "verify_e12_manifest" in sources[1].read_text(encoding="utf-8")
    assert "r14eval" not in sources[0].read_text(encoding="utf-8")
    # Controls are forbidden from --teacher-outcome-topk; only dense saves.
    core = sources[0].read_text(encoding="utf-8")
    assert "only valid with --model" in core
    assert "jepa_rollout" not in [
        line for line in core.splitlines()
        if "outcome_rollout" not in line
        and "must not" not in line
        and "not emit" not in line]
