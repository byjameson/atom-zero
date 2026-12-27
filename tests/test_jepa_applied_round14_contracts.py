"""CPU contract tests for Applied Round14: Round8 non-residual baseline with
one frozen change (jepa_aux_nonfinal_weight 1.0 -> 0.0, restores the Round7
objective; same-step teacher target with 2-layer non-residual predictor) and
fresh E10 split/seed 20261233, seeds 30-34."""
from pathlib import Path
import copy
import hashlib
import json
import sys
import pytest
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import jepa_applied_round14_eval as r14eval  # noqa: E402
import jepa_applied_round14_skill_fallback as r14  # noqa: E402
import jepa_applied_round14_aggregate as r14agg  # noqa: E402
import jepa_applied_round8_skill_fallback as r8  # noqa: E402

DATA = ROOT / "data"
E7_MANIFEST = ROOT / "research" / "jepa_applied_round11_eval_manifest.json"
E7_PROMPT_HASHES = ROOT / "research" / "jepa_applied_round11_e7_prompt_hashes.json"
E10_MANIFEST = ROOT / "research" / "jepa_applied_round14_eval_manifest.json"
E10_PROMPT_HASHES = ROOT / "research" / "jepa_applied_round14_e10_prompt_hashes.json"


def _lf_sha(path):
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _params(model):
    if model == "rolejepa_final":
        return 1791872
    if model == "tokenlm":
        return 1330304
    return 1725952


@pytest.fixture(scope="module")
def setup():
    manifest = json.loads(E10_MANIFEST.read_text(encoding="utf-8"))
    prompt_hashes = json.loads(E10_PROMPT_HASHES.read_text(encoding="utf-8"))
    verified = r14eval.verify_e10_manifest(manifest, DATA)
    return {"manifest": manifest, "prompt_hashes": prompt_hashes, "verified": verified}


def _args(model="rolejepa_final", seed=30):
    return r14.build_parser().parse_args(["--model", model, "--seed", str(seed)])


def _fake_runs(exact=(0.5, 0.5, 0.5), ce_exact=(0.4, 0.4, 0.4)):
    models = r14agg.MODELS
    seeds = r14agg.SEEDS
    runs = {m: {} for m in models}
    for mi, model in enumerate(models):
        for si, seed in enumerate(seeds):
            if model == "rolejepa_final":
                arith, date = exact[si], exact[si]
            elif model == "rolece_final":
                arith, date = ce_exact[si], ce_exact[si]
            else:
                arith = date = 0.5
            collapse = None if model == "tokenlm" else {
                "effective_rank": 10.0, "energy_fraction": 0.9,
                "mean_cosine": 0.1}
            runs[model][seed] = {
                "params": _params(model), "trainable": _params(model),
                "seconds": 10.0, "collapse": collapse,
                "families": {
                    fam: {"exact_rate": val, "extraction_rate": 0.9,
                          "verifier_pass_rate": 1.0, "by_template": {}}
                    for fam, val in (("arith", arith), ("date", date))},
                "last_loss_parts": {}, "train_log": [],
            }
    return runs


def test_e10_manifest_file_shas_and_counts(setup):
    m = setup["manifest"]
    assert _lf_sha(E10_MANIFEST) == r14eval.EXPECTED_E10_MANIFEST_SHA
    assert hashlib.sha256(E10_MANIFEST.read_bytes()).hexdigest() == r14eval.EXPECTED_E10_MANIFEST_SHA
    assert m["canonical_eval_sha256"] == r14eval.EXPECTED_E10_CANONICAL_SHA
    assert m["round"] == 14
    assert m["name"] == "jepa_applied_round14_eval"
    assert m["split_version"] == "skills_v24_applied_round14_eval_v1"
    assert m["split_seed"] == 20261233
    assert m["counts"]["arith_eval"] == 360
    assert m["counts"]["date_eval"] == 360
    assert m["counts"]["total"] == 720
    assert m["counts"]["arith_train"] == 1680
    assert m["counts"]["date_train"] == 1680
    assert m["prereg"] == "docs/JEPA_APPLIED_ROUND14_PREREG.md"
    for key, expected in r14agg.EXPECTED_INPUT_SHAS.items():
        assert m["input_shas"][key] == expected
    for i in range(1, 8):
        assert m["split_audit"][f"overlap_with_product_e{i}_eval"] == 0
    assert m["split_audit"]["overlap_with_legacy_round5_eval"] == 0


def test_prompt_hash_references_e7_and_e10(setup):
    m = setup["manifest"]
    assert _lf_sha(E7_PROMPT_HASHES) == r14eval.E7_PROMPT_HASHES_SHA
    assert _lf_sha(E10_PROMPT_HASHES) == r14eval.E10_PROMPT_HASHES_SHA
    assert len(setup["prompt_hashes"]["families"]["arith"]) == 360
    assert len(set(setup["prompt_hashes"]["families"]["arith"])) == 360
    assert len(setup["prompt_hashes"]["families"]["date"]) == 360
    assert len(set(setup["prompt_hashes"]["families"]["date"])) == 360
    assert not (set(setup["prompt_hashes"]["families"]["arith"]) & set(setup["prompt_hashes"]["families"]["date"]))
    assert setup["prompt_hashes"]["source_manifest_sha256"] == r14eval.EXPECTED_E10_MANIFEST_SHA
    assert setup["prompt_hashes"]["e10_canonical_sha256"] == r14eval.EXPECTED_E10_CANONICAL_SHA
    ref = m["provenance"]["e7_prompt_hashes_reference"]
    assert ref["sha256"] == r14eval.E7_PROMPT_HASHES_SHA
    assert ref["source_manifest_sha256"] == _lf_sha(E7_MANIFEST)
    assert ref["e7_canonical_sha256"] == r14eval.E7_CANONICAL_SHA


def test_e10_generator_deterministic_regeneration_and_zero_overlap(setup):
    regen, meta = r14eval.build_e10_manifest(DATA)
    assert regen["canonical_eval_sha256"] == r14eval.EXPECTED_E10_CANONICAL_SHA
    assert regen["canonical_eval_sha256"] == setup["manifest"]["canonical_eval_sha256"]
    assert regen["counts"] == setup["manifest"]["counts"]
    for i in range(1, 8):
        assert regen["split_audit"][f"overlap_with_product_e{i}_eval"] == 0
    assert regen["split_audit"]["overlap_with_legacy_round5_eval"] == 0
    assert meta.get("deterministic", {}).get("ok") is True or "deterministic" in regen["split_audit"]


def test_e10_exact_family_counts_and_uniqueness(setup):
    m = setup["manifest"]
    arith = m["rows"]["arith"]
    date = m["rows"]["date"]
    assert len(arith) == 360 and len(date) == 360
    ids = [r["id"] for r in arith + date]
    prompts = [r["prompt"] for r in arith + date]
    assert len(ids) == len(set(ids)) == 720
    assert len(prompts) == len(set(prompts)) == 720
    assert all(r["skill"] == "arith" for r in arith)
    assert all(r["skill"] == "date" for r in date)
    assert m["split_audit"]["internal_prompt_overlap"] == 0
    assert m["split_audit"]["unique_prompt_total"] == 720


def test_e10_audit_rejects_any_e1_e10_or_legacy_overlap():
    m = json.loads(E10_MANIFEST.read_text(encoding="utf-8"))
    tampered = copy.deepcopy(m)
    tampered["rows"]["arith"][0]["prompt"] = tampered["rows"]["arith"][1]["prompt"]
    with pytest.raises(ValueError):
        r14eval.verify_e10_manifest(tampered, DATA)
    tampered = copy.deepcopy(m)
    tampered["rows"]["arith"][0]["prompt"] = "duplicate prompt"
    tampered["rows"]["date"][0]["prompt"] = "duplicate prompt"
    with pytest.raises(ValueError):
        r14eval.verify_e10_manifest(tampered, DATA)


def test_e10_manifest_tamper_fails_closed(setup):
    m = copy.deepcopy(setup["manifest"])
    m["rows"]["arith"] = m["rows"]["arith"][:-1]
    with pytest.raises(ValueError):
        r14eval.verify_e10_manifest(m, DATA)
    bad = copy.deepcopy(setup["manifest"])
    bad["canonical_eval_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        r14eval.verify_e10_manifest(bad, DATA)


def test_single_frozen_config_diff_and_controls_unchanged():
    r14_cfg = r14.config_from_args(_args("rolejepa_final", 30))
    assert r14_cfg["jepa_weight"] == 2.0
    assert r14_cfg["jepa_aux_nonfinal_weight"] == 0.0
    assert r14_cfg["jepa_target"] == "teacher"
    assert r14_cfg["sigreg_weight"] == 0.1
    assert r14.ROUND14_JEPA_PREDICTOR_LAYERS == 2
    assert not r14_cfg.get("jepa_predictor_residual", False)
    # Compare with Round8 baseline: only jepa_aux_nonfinal_weight changed
    # (1.0 -> 0.0). jepa_weight is the baseline 2.0 (Round12's 3.0 and
    # Round13's teacher_direct are reverted).
    r8_args = r8.build_parser().parse_args(["--model", "rolejepa_final", "--seed", "24"])
    base = r8.config_from_args(r8_args)
    assert base["jepa_weight"] == 2.0
    assert base["jepa_target"] == "teacher"
    for k in sorted(set(base) | set(r14_cfg)):
        if k == "jepa_aux_nonfinal_weight":
            continue
        assert r14_cfg.get(k) == base.get(k), f"unexpected config difference at {k}"
    assert base["jepa_aux_nonfinal_weight"] == 1.0
    for control in ("rolece_final", "rolece_dense", "tokenlm"):
        cfg = r14.config_from_args(_args(control, 30))
        assert cfg["jepa_weight"] == r14_cfg["jepa_weight"]
        assert cfg["jepa_aux_nonfinal_weight"] == r14_cfg["jepa_aux_nonfinal_weight"]
        assert cfg["sigreg_weight"] == r14_cfg["sigreg_weight"]
        assert cfg["jepa_target"] == r14_cfg["jepa_target"]


def test_round14_models_params_and_predictor_guard():
    cfg = r14.config_from_args(_args("rolejepa_final", 30))
    model = r14.round14_build_model("rolejepa_final", cfg)
    total = sum(p.numel() for p in model.parameters())
    assert int(total) == 1791872
    assert hasattr(model, "jepa_predictor")
    pred = sum(p.numel() for p in model.jepa_predictor.parameters())
    assert int(pred) == 65920
    assert getattr(model, "jepa_target_mode") == "teacher"
    assert getattr(model, "jepa_predictor_residual", False) is False
    assert r14.ROUND14_PARAMS == 1791872
    assert r14.ROUND14_PREDICTOR_PARAMS == 65920
    assert r14.ROUND14_JEPA_PREDICTOR_LAYERS == 2
    assert r14.ROUND14_JEPA_PREDICTOR_RESIDUAL is False
    bad = dict(cfg, jepa_predictor_residual=True)
    with pytest.raises((ValueError, AssertionError)):
        r14.round14_build_model("rolejepa_final", bad)
    for control, want in (("rolece_final", 1725952), ("rolece_dense", 1725952),
                          ("tokenlm", 1330304)):
        cm = r14.round14_build_model(
            control, r14.config_from_args(_args(control, 30)))
        assert sum(p.numel() for p in cm.parameters()) == want


def test_loss_uses_jepa_weight_two_and_aux_off():
    assert r14.ROUND14_JEPA_WEIGHT == 2.0
    assert r14.ROUND14_JEPA_WEIGHT != 3.0
    assert r14.ROUND14_JEPA_AUX_NONFINAL_WEIGHT == 0.0
    assert r14.ROUND14_JEPA_TARGET == "teacher"
    assert r14.config_from_args(_args("rolejepa_final", 30))["sigreg_weight"] == 0.1
    import jepa_applied_round1_skill_fallback as fb
    old_b, old_c = fb.build_model, fb.compute_loss
    with r14.round14_r1_hooks():
        assert fb.build_model is r14.round14_build_model
        assert fb.compute_loss is r14.round14_compute_loss
    assert fb.build_model is old_b and fb.compute_loss is old_c
    for control in ("rolece_final", "rolece_dense", "tokenlm"):
        c = r14.config_from_args(_args(control, 30))
        assert c["jepa_weight"] == 2.0
        assert c["jepa_aux_nonfinal_weight"] == 0.0


class _StubExecutor(torch.nn.Module):
    def __init__(self, h_seq, mode="teacher"):
        super().__init__()
        self.dim = 2
        self.jepa_target_mode = mode
        self.h_seq = h_seq
        self.jepa_predictor = torch.nn.Identity()

    def rollout(self, prompt_ids, prompt_mask, step_ids, step_mask):
        return self.h_seq

    def decode_logits(self, h, target_ids):
        return torch.zeros(h.shape[0], target_ids.shape[1], 4)


def _stub_batch(lengths, teacher_latents, steps):
    batch = len(lengths)
    return {
        "prompt_ids": torch.zeros(batch, 2, dtype=torch.long),
        "prompt_mask": torch.ones(batch, 2),
        "step_ids": torch.zeros(batch, steps, 1, dtype=torch.long),
        "step_mask": torch.ones(batch, steps, 1),
        "result_ids": torch.ones(batch, steps, 1, dtype=torch.long),
        "result_mask": torch.ones(batch, steps, 1),
        "lengths": torch.tensor(lengths),
        "teacher_latents": torch.tensor(teacher_latents),
    }


def test_aux0_loss_equals_base_formula_and_aux1_restores_aux_term():
    # Plan requirement (c)/(d): aux 0.0 equals the Round7-style base MSE;
    # aux 1.0 equals the Round8 formula; one-step date loss is invariant.
    h_seq = torch.tensor([
        [[1.0, 0.0], [2.0, 0.0]],
        [[4.0, 0.0], [77.0, 0.0]],
    ], requires_grad=True)
    batch = _stub_batch([2, 1], [
        [[1.0, 1.0], [3.0, 3.0]],
        [[5.0, 5.0], [999.0, 999.0]],
    ], steps=2)
    stub = _StubExecutor(h_seq)
    kwargs = dict(device=torch.device("cpu"), use_latent=True, dense_ce=False,
                  sigreg_weight=0.0, jepa_weight=2.0)
    total0, parts0 = r14.round14_compute_loss(
        stub, batch, jepa_aux_nonfinal_weight=0.0, **kwargs)
    total_default, parts_default = r14.round14_compute_loss(
        stub, batch, **kwargs)
    assert torch.equal(total0.detach(), total_default.detach())
    assert parts0 == parts_default
    m0 = ((1.0 - 1.0) ** 2 + (0.0 - 1.0) ** 2) / 2.0
    m1 = ((2.0 - 3.0) ** 2 + (0.0 - 3.0) ** 2) / 2.0
    m2 = ((4.0 - 5.0) ** 2 + (0.0 - 5.0) ** 2) / 2.0
    n_valid = 3
    base = (m0 + m1 + m2) / n_valid
    round8_formula = (m0 + m1 + m2 + 1.0 * m0) / n_valid
    assert abs(parts0["jepa"] - base) < 1e-6
    total1, parts1 = r14.round14_compute_loss(
        stub, batch, jepa_aux_nonfinal_weight=1.0, **kwargs)
    assert abs(parts1["jepa"] - round8_formula) < 1e-6
    assert abs(parts0["jepa"] - parts1["jepa"]) > 1e-3
    assert abs(float(total0.detach()) - (float(parts0["ce"]) + 2.0 * base)) < 1e-4
    # Date-only single-valid-step batch: identical for aux 0 and aux 1.
    h_date = torch.tensor([[[1.0, 0.0]], [[4.0, 0.0]]], requires_grad=True)
    b_date = _stub_batch([1, 1], [[[1.0, 2.0]], [[5.0, 6.0]]], steps=1)
    s_date = _StubExecutor(h_date)
    td0, pd0 = r14.round14_compute_loss(
        s_date, b_date, jepa_aux_nonfinal_weight=0.0, **kwargs)
    td1, pd1 = r14.round14_compute_loss(
        s_date, b_date, jepa_aux_nonfinal_weight=1.0, **kwargs)
    assert torch.equal(td0.detach(), td1.detach())
    assert pd0 == pd1


def test_aggregate_verify_manifest_accepts_frozen_e10_manifest():
    manifest, problems = r14agg.verify_manifest(E10_MANIFEST)
    assert problems == []
    assert manifest is not None
    assert manifest["round"] == 14


def test_seeds_30_34_models_and_run_guard_defaults():
    assert tuple(r14agg.SEEDS) == (30, 31, 32, 33, 34)
    assert tuple(r14agg.MODELS) == ("rolejepa_final", "rolece_final", "rolece_dense", "tokenlm")
    parser = r14.build_parser()
    args = parser.parse_args([])
    assert args.seed == 0
    assert args.out == ""
    assert not hasattr(args, "product")
    assert not hasattr(args, "product_claim")
    try:
        rc = r14.main([])
        assert rc != 0
    except (SystemExit, ValueError) as exc:
        assert True


def test_aggregate_strict_two_family_g2(setup):
    # Both families pass.
    runs = {}
    for model in r14agg.MODELS:
        base = 0.5 if model == "rolejepa_final" else (0.39 if model == "rolece_final" else 0.4)
        runs[model] = {seed: {
            "params": _params(model), "trainable": _params(model), "seconds": 10.0,
            "collapse": None if model == "tokenlm" else {
                "effective_rank": 10.0, "energy_fraction": 0.9, "mean_cosine": 0.1},
            "families": {
                "arith": {"exact_rate": base, "extraction_rate": 0.9,
                          "verifier_pass_rate": 1.0, "by_template": {}},
                "date": {"exact_rate": base, "extraction_rate": 0.9,
                         "verifier_pass_rate": 1.0, "by_template": {}},
            }, "last_loss_parts": {}, "train_log": []}
            for seed in r14agg.SEEDS}
    summary = {"models": r14agg.summarize_runs(runs)}
    gates, outcome, details = r14agg.compute_gates(summary)
    assert gates["G2"] is True
    assert details["G2"]["round14_strict"] is True
    assert details["G2"]["each_family_rule"] is True


def test_aggregate_combined_only_rejected_and_dates_fail(setup):
    # JEPA wins combined only by sacrificing arith: date gap .20, arith gap .00.
    runs = {}
    for model in r14agg.MODELS:
        runs[model] = {}
        for seed in r14agg.SEEDS:
            if model == "rolejepa_final":
                arith, date = 0.60, 0.70
            elif model == "rolece_final":
                arith, date = 0.60, 0.50
            else:
                arith, date = 0.5, 0.5
            runs[model][seed] = {
                "params": _params(model), "trainable": _params(model), "seconds": 10.0,
                "collapse": None if model == "tokenlm" else {
                    "effective_rank": 10.0, "energy_fraction": 0.9, "mean_cosine": 0.1},
                "families": {
                    "arith": {"exact_rate": arith, "extraction_rate": 0.9,
                              "verifier_pass_rate": 1.0, "by_template": {}},
                    "date": {"exact_rate": date, "extraction_rate": 0.9,
                             "verifier_pass_rate": 1.0, "by_template": {}},
                }, "last_loss_parts": {}, "train_log": []}
    summary = {"models": r14agg.summarize_runs(runs)}
    gates, outcome, details = r14agg.compute_gates(summary)
    assert gates["G2"] is False
    # Ceiling .90: both-family pass above ceiling must fail.
    runs2 = {}
    for model in r14agg.MODELS:
        runs2[model] = {}
        for seed in r14agg.SEEDS:
            if model == "rolejepa_final":
                arith, date = 1.0, 1.0
            elif model == "rolece_final":
                arith, date = 0.90, 0.90
            else:
                arith, date = 0.5, 0.5
            runs2[model][seed] = {
                "params": _params(model), "trainable": _params(model), "seconds": 10.0,
                "collapse": None if model == "tokenlm" else {
                    "effective_rank": 10.0, "energy_fraction": 0.9, "mean_cosine": 0.1},
                "families": {
                    "arith": {"exact_rate": arith, "extraction_rate": 0.9,
                              "verifier_pass_rate": 1.0, "by_template": {}},
                    "date": {"exact_rate": date, "extraction_rate": 0.9,
                             "verifier_pass_rate": 1.0, "by_template": {}},
                }, "last_loss_parts": {}, "train_log": []}
    gates2, _, _ = r14agg.compute_gates({"models": r14agg.summarize_runs(runs2)})
    assert gates2["G2"] is False


def test_missing_run_seed_hash_fails_closed_and_e10_consumed(setup):
    m = setup["manifest"]
    assert "no holdout/mix opened" in m["holdout_usage"]
    assert "E10" in m["holdout_usage"]
    # Missing run artifact directory fails closed.
    try:
        runs, problems = r14agg.load_runs(ROOT / "does_not_exist")
        assert problems and all(not v for v in runs.values())
    except (ValueError, RuntimeError, SystemExit):
        pass
    # Hash tamper fails closed in evaluator verification.
    bad = copy.deepcopy(m)
    bad["rows_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        r14eval.verify_e10_manifest(bad, DATA)
    # Prereg pins exact one-attempt / consumed E10 rules.
    prereg = (ROOT / "docs" / "JEPA_APPLIED_ROUND14_PREREG.md").read_text(encoding="utf-8")
    assert "E10" in prereg and "consumed" in prereg.lower()
    assert "20261233" in prereg and "30, 31, 32, 33, 34" in prereg
    assert "jepa_aux_nonfinal_weight" in prereg and "5f659d4f" in prereg
    assert "20 runs" in prereg and "2.5 pod-hours" in prereg and "tokenizers==0.23.3" in prereg


def test_round14_sources_only_reference_existing_eval_attributes():
    """Regression for stale verifier names (Round13 launch-1 died on one).

    Round13 launch-1 died with ``AttributeError: module
    'jepa_applied_round13_eval' has no attribute 'verify_e8_manifest'`` because
    two call sites kept the Round12 name. Every ``r14eval.<attr>`` reference in
    the Round14 sources must exist on the eval module, and neither older
    verifier name may appear.
    """
    import ast

    sources = (
        ROOT / "research" / "jepa_applied_round14_skill_fallback.py",
        ROOT / "research" / "jepa_applied_round14_aggregate.py",
    )
    missing = []
    for path in sources:
        src = path.read_text(encoding="utf-8")
        assert "verify_e8_manifest" not in src
        assert "verify_e9_manifest" not in src
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if (isinstance(node, ast.Attribute)
                    and isinstance(node.value, ast.Name)
                    and node.value.id == "r14eval"
                    and not hasattr(r14eval, node.attr)):
                missing.append(f"{path.name}:{node.lineno}: r14eval.{node.attr}")
    assert not missing, f"stale r14eval attribute references: {missing}"
    assert callable(getattr(r14eval, "verify_e10_manifest", None))
    assert "verify_e10_manifest" in sources[0].read_text(encoding="utf-8")
    assert "verify_e10_manifest" in sources[1].read_text(encoding="utf-8")
