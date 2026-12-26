"""CPU contract tests for Applied Round13: Round8 non-residual baseline with
one frozen change (jepa_target teacher -> teacher_direct, identity alignment,
rolejepa_final only; predictor removed) and fresh E9."""
from pathlib import Path
import copy
import hashlib
import json
import sys
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import jepa_applied_round13_eval as r13eval  # noqa: E402
import jepa_applied_round13_skill_fallback as r13  # noqa: E402
import jepa_applied_round13_aggregate as r13agg  # noqa: E402
import jepa_applied_round8_skill_fallback as r8  # noqa: E402

DATA = ROOT / "data"
E7_MANIFEST = ROOT / "research" / "jepa_applied_round11_eval_manifest.json"
E7_PROMPT_HASHES = ROOT / "research" / "jepa_applied_round11_e7_prompt_hashes.json"
E9_MANIFEST = ROOT / "research" / "jepa_applied_round13_eval_manifest.json"
E9_PROMPT_HASHES = ROOT / "research" / "jepa_applied_round13_e9_prompt_hashes.json"


def _lf_sha(path):
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


@pytest.fixture(scope="module")
def setup():
    manifest = json.loads(E9_MANIFEST.read_text(encoding="utf-8"))
    prompt_hashes = json.loads(E9_PROMPT_HASHES.read_text(encoding="utf-8"))
    verified = r13eval.verify_e9_manifest(manifest, DATA)
    return {"manifest": manifest, "prompt_hashes": prompt_hashes, "verified": verified}


def _args(model="rolejepa_final", seed=27):
    return r13.build_parser().parse_args(["--model", model, "--seed", str(seed)])


def _fake_runs(exact=(0.5, 0.5, 0.5), ce_exact=(0.4, 0.4, 0.4)):
    models = r13agg.MODELS
    seeds = r13agg.SEEDS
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
                "params": 1725952, "trainable": 1725952,
                "seconds": 10.0, "collapse": collapse,
                "families": {
                    fam: {"exact_rate": val, "extraction_rate": 0.9,
                          "verifier_pass_rate": 1.0, "by_template": {}}
                    for fam, val in (("arith", arith), ("date", date))},
                "last_loss_parts": {}, "train_log": [],
            }
    return runs


def test_e9_manifest_file_shas_and_counts(setup):
    m = setup["manifest"]
    assert _lf_sha(E9_MANIFEST) == r13eval.EXPECTED_E9_MANIFEST_SHA
    assert hashlib.sha256(E9_MANIFEST.read_bytes()).hexdigest() == r13eval.EXPECTED_E9_MANIFEST_SHA
    assert m["canonical_eval_sha256"] == r13eval.EXPECTED_E9_CANONICAL_SHA
    assert m["round"] == 13
    assert m["name"] == "jepa_applied_round13_eval"
    assert m["split_version"] == "skills_v24_applied_round13_eval_v1"
    assert m["split_seed"] == 20261232
    assert m["counts"]["arith_eval"] == 360
    assert m["counts"]["date_eval"] == 360
    assert m["counts"]["total"] == 720
    assert m["counts"]["arith_train"] == 1680
    assert m["counts"]["date_train"] == 1680
    assert m["prereg"] == "docs/JEPA_APPLIED_ROUND13_PREREG.md"
    for key, expected in r13agg.EXPECTED_INPUT_SHAS.items():
        assert m["input_shas"][key] == expected
    for i in range(1, 8):
        assert m["split_audit"][f"overlap_with_product_e{i}_eval"] == 0
    assert m["split_audit"]["overlap_with_legacy_round5_eval"] == 0


def test_prompt_hash_references_e7_and_e9(setup):
    m = setup["manifest"]
    assert _lf_sha(E7_PROMPT_HASHES) == r13eval.E7_PROMPT_HASHES_SHA
    assert _lf_sha(E9_PROMPT_HASHES) == r13eval.E9_PROMPT_HASHES_SHA
    assert len(setup["prompt_hashes"]["families"]["arith"]) == 360
    assert len(set(setup["prompt_hashes"]["families"]["arith"])) == 360
    assert len(setup["prompt_hashes"]["families"]["date"]) == 360
    assert len(set(setup["prompt_hashes"]["families"]["date"])) == 360
    assert not (set(setup["prompt_hashes"]["families"]["arith"]) & set(setup["prompt_hashes"]["families"]["date"]))
    assert setup["prompt_hashes"]["source_manifest_sha256"] == r13eval.EXPECTED_E9_MANIFEST_SHA
    assert setup["prompt_hashes"]["e9_canonical_sha256"] == r13eval.EXPECTED_E9_CANONICAL_SHA
    ref = m["provenance"]["e7_prompt_hashes_reference"]
    assert ref["sha256"] == r13eval.E7_PROMPT_HASHES_SHA
    assert ref["source_manifest_sha256"] == _lf_sha(E7_MANIFEST)
    assert ref["e7_canonical_sha256"] == r13eval.E7_CANONICAL_SHA


def test_e9_generator_deterministic_regeneration_and_zero_overlap(setup):
    regen, meta = r13eval.build_e9_manifest(DATA)
    assert regen["canonical_eval_sha256"] == r13eval.EXPECTED_E9_CANONICAL_SHA
    assert regen["canonical_eval_sha256"] == setup["manifest"]["canonical_eval_sha256"]
    assert regen["counts"] == setup["manifest"]["counts"]
    for i in range(1, 8):
        assert regen["split_audit"][f"overlap_with_product_e{i}_eval"] == 0
    assert regen["split_audit"]["overlap_with_legacy_round5_eval"] == 0
    assert meta.get("deterministic", {}).get("ok") is True or "deterministic" in regen["split_audit"]


def test_e9_exact_family_counts_and_uniqueness(setup):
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


def test_e9_audit_rejects_any_e1_e7_or_legacy_overlap():
    m = json.loads(E9_MANIFEST.read_text(encoding="utf-8"))
    tampered = copy.deepcopy(m)
    tampered["rows"]["arith"][0]["prompt"] = tampered["rows"]["arith"][1]["prompt"]
    with pytest.raises(ValueError):
        r13eval.verify_e9_manifest(tampered, DATA)
    tampered = copy.deepcopy(m)
    tampered["rows"]["arith"][0]["prompt"] = "duplicate prompt"
    tampered["rows"]["date"][0]["prompt"] = "duplicate prompt"
    with pytest.raises(ValueError):
        r13eval.verify_e9_manifest(tampered, DATA)


def test_e9_manifest_tamper_fails_closed(setup):
    m = copy.deepcopy(setup["manifest"])
    m["rows"]["arith"] = m["rows"]["arith"][:-1]
    with pytest.raises(ValueError):
        r13eval.verify_e9_manifest(m, DATA)
    bad = copy.deepcopy(setup["manifest"])
    bad["canonical_eval_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        r13eval.verify_e9_manifest(bad, DATA)


def test_single_frozen_config_diff_and_controls_unchanged():
    r13_cfg = r13.config_from_args(_args("rolejepa_final", 27))
    assert r13_cfg["jepa_weight"] == 2.0
    assert r13_cfg["jepa_aux_nonfinal_weight"] == 1.0
    assert r13_cfg["jepa_target"] == "teacher_direct"
    assert r13_cfg["sigreg_weight"] == 0.1
    assert r13.ROUND13_JEPA_PREDICTOR_LAYERS == 0
    assert not r13_cfg.get("jepa_predictor_residual", False)
    # Compare with Round8 baseline: only jepa_target is changed (teacher ->
    # teacher_direct). jepa_weight is the Round8 baseline 2.0 (Round12's 3.0
    # was its own single change and is reverted here).
    r8_args = r8.build_parser().parse_args(["--model", "rolejepa_final", "--seed", "24"])
    base = r8.config_from_args(r8_args)
    assert base["jepa_weight"] == 2.0
    assert base["jepa_target"] == "teacher"
    for k in sorted(set(base) | set(r13_cfg)):
        if k == "jepa_target":
            continue
        assert r13_cfg.get(k) == base.get(k), f"unexpected config difference at {k}"
    assert r13_cfg["jepa_aux_nonfinal_weight"] == 1.0
    for control in ("rolece_final", "rolece_dense", "tokenlm"):
        cfg = r13.config_from_args(_args(control, 27))
        assert cfg["jepa_weight"] == r13_cfg["jepa_weight"]
        assert cfg["jepa_aux_nonfinal_weight"] == r13_cfg["jepa_aux_nonfinal_weight"]
        assert cfg["sigreg_weight"] == r13_cfg["sigreg_weight"]
        assert cfg["jepa_target"] == r13_cfg["jepa_target"]


def test_round13_models_params_and_residual_guard():
    cfg = r13.config_from_args(_args("rolejepa_final", 27))
    model = r13.round13_build_model("rolejepa_final", cfg)
    total = sum(p.numel() for p in model.parameters())
    assert int(total) == 1725952
    assert not hasattr(model, "jepa_predictor")
    assert getattr(model, "jepa_predictor_residual", False) is False
    assert r13.ROUND13_PARAMS == 1725952
    assert r13.ROUND13_PREDICTOR_PARAMS == 0
    assert r13.ROUND13_JEPA_PREDICTOR_LAYERS == 0
    assert r13.ROUND13_JEPA_PREDICTOR_RESIDUAL is False
    bad = dict(cfg, jepa_predictor_residual=True)
    with pytest.raises((ValueError, AssertionError)):
        r13.round13_build_model("rolejepa_final", bad)


def test_loss_uses_jepa_weight_two_and_teacher_direct_identity():
    assert r13.ROUND13_JEPA_WEIGHT == 2.0
    assert r13.ROUND13_JEPA_WEIGHT != 3.0
    assert r13.ROUND13_JEPA_AUX_NONFINAL_WEIGHT == 1.0
    assert r13.ROUND13_JEPA_TARGET == "teacher_direct"
    assert r13.config_from_args(_args("rolejepa_final", 27))["sigreg_weight"] == 0.1
    import jepa_applied_round1_skill_fallback as fb
    old_b, old_c = fb.build_model, fb.compute_loss
    with r13.round13_r1_hooks():
        assert fb.build_model is r13.round13_build_model
        assert fb.compute_loss is r13.round13_compute_loss
    assert fb.build_model is old_b and fb.compute_loss is old_c
    for control in ("rolece_final", "rolece_dense", "tokenlm"):
        c = r13.config_from_args(_args(control, 27))
        assert c["jepa_weight"] == 2.0
        assert c["jepa_aux_nonfinal_weight"] == 1.0


def test_seeds_27_29_models_and_run_guard_defaults():
    assert tuple(r13agg.SEEDS) == (27, 28, 29)
    assert tuple(r13agg.MODELS) == ("rolejepa_final", "rolece_final", "rolece_dense", "tokenlm")
    parser = r13.build_parser()
    args = parser.parse_args([])
    assert args.seed == 0
    assert args.out == ""
    assert not hasattr(args, "product")
    assert not hasattr(args, "product_claim")
    try:
        rc = r13.main([])
        assert rc != 0
    except (SystemExit, ValueError) as exc:
        assert True


def test_aggregate_strict_two_family_g2(setup):
    # Both families pass.
    runs = {}
    for model in r13agg.MODELS:
        base = 0.5 if model == "rolejepa_final" else (0.39 if model == "rolece_final" else 0.4)
        runs[model] = {seed: {
            "params": 1725952, "trainable": 1725952, "seconds": 10.0,
            "collapse": None if model == "tokenlm" else {
                "effective_rank": 10.0, "energy_fraction": 0.9, "mean_cosine": 0.1},
            "families": {
                "arith": {"exact_rate": base, "extraction_rate": 0.9,
                          "verifier_pass_rate": 1.0, "by_template": {}},
                "date": {"exact_rate": base, "extraction_rate": 0.9,
                         "verifier_pass_rate": 1.0, "by_template": {}},
            }, "last_loss_parts": {}, "train_log": []}
            for seed in r13agg.SEEDS}
    summary = {"models": r13agg.summarize_runs(runs)}
    gates, outcome, details = r13agg.compute_gates(summary)
    assert gates["G2"] is True
    assert details.get("G2", {}).get("strict_per_family") is not False


def test_aggregate_combined_only_rejected_and_dates_fail(setup):
    # JEPA wins combined only by sacrificing arith: date gap .20, arith gap .00.
    runs = {}
    for model in r13agg.MODELS:
        runs[model] = {}
        for seed in r13agg.SEEDS:
            if model == "rolejepa_final":
                arith, date = 0.60, 0.70
            elif model == "rolece_final":
                arith, date = 0.60, 0.50
            else:
                arith, date = 0.5, 0.5
            runs[model][seed] = {
                "params": 1725952, "trainable": 1725952, "seconds": 10.0,
                "collapse": None if model == "tokenlm" else {
                    "effective_rank": 10.0, "energy_fraction": 0.9, "mean_cosine": 0.1},
                "families": {
                    "arith": {"exact_rate": arith, "extraction_rate": 0.9,
                              "verifier_pass_rate": 1.0, "by_template": {}},
                    "date": {"exact_rate": date, "extraction_rate": 0.9,
                             "verifier_pass_rate": 1.0, "by_template": {}},
                }, "last_loss_parts": {}, "train_log": []}
    summary = {"models": r13agg.summarize_runs(runs)}
    gates, outcome, details = r13agg.compute_gates(summary)
    assert gates["G2"] is False
    # Ceiling .90: both-family pass above ceiling must fail.
    runs2 = {}
    for model in r13agg.MODELS:
        runs2[model] = {}
        for seed in r13agg.SEEDS:
            if model == "rolejepa_final":
                arith, date = 1.0, 1.0
            elif model == "rolece_final":
                arith, date = 0.90, 0.90
            else:
                arith, date = 0.5, 0.5
            runs2[model][seed] = {
                "params": 1725952, "trainable": 1725952, "seconds": 10.0,
                "collapse": None if model == "tokenlm" else {
                    "effective_rank": 10.0, "energy_fraction": 0.9, "mean_cosine": 0.1},
                "families": {
                    "arith": {"exact_rate": arith, "extraction_rate": 0.9,
                              "verifier_pass_rate": 1.0, "by_template": {}},
                    "date": {"exact_rate": date, "extraction_rate": 0.9,
                             "verifier_pass_rate": 1.0, "by_template": {}},
                }, "last_loss_parts": {}, "train_log": []}
    gates2, _, _ = r13agg.compute_gates({"models": r13agg.summarize_runs(runs2)})
    assert gates2["G2"] is False


def test_missing_run_seed_hash_fails_closed_and_e9_consumed(setup):
    m = setup["manifest"]
    assert "no holdout/mix opened" in m["holdout_usage"]
    assert "E9" in m["holdout_usage"]
    # Missing run artifact directory fails closed.
    try:
        runs, problems = r13agg.load_runs(ROOT / "does_not_exist")
        assert problems and all(not v for v in runs.values())
    except (ValueError, RuntimeError, SystemExit):
        pass
    # Hash tamper fails closed in evaluator verification.
    bad = copy.deepcopy(m)
    bad["rows_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        r13eval.verify_e9_manifest(bad, DATA)
    # Prereg pins exact one-attempt / consumed E9 rules.
    prereg = (ROOT / "docs" / "JEPA_APPLIED_ROUND13_PREREG.md").read_text(encoding="utf-8")
    assert "E9" in prereg and "consumed" in prereg.lower()
    assert "20261232" in prereg and "27, 28, 29" in prereg
    assert "teacher_direct" in prereg and "498d084e" in prereg
    assert "12 runs" in prereg and "1 pod-hour" in prereg and "tokenizers==0.23.3" in prereg


def test_round13_sources_only_reference_existing_eval_attributes():
    """Regression for the aborted first live launch (stale Round12 attr name).

    The first launch died in the first manifest verification with
    ``AttributeError: module 'jepa_applied_round13_eval' has no attribute
    'verify_e8_manifest'`` because two call sites kept the Round12 verifier
    name. Every ``r13eval.<attr>`` reference in the Round13 sources must
    exist on the eval module.
    """
    import ast

    sources = (
        ROOT / "research" / "jepa_applied_round13_skill_fallback.py",
        ROOT / "research" / "jepa_applied_round13_aggregate.py",
    )
    missing = []
    for path in sources:
        src = path.read_text(encoding="utf-8")
        assert "verify_e8_manifest" not in src
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if (isinstance(node, ast.Attribute)
                    and isinstance(node.value, ast.Name)
                    and node.value.id == "r13eval"
                    and not hasattr(r13eval, node.attr)):
                missing.append(f"{path.name}:{node.lineno}: r13eval.{node.attr}")
    assert not missing, f"stale r13eval attribute references: {missing}"
    assert callable(getattr(r13eval, "verify_e9_manifest", None))
    assert "verify_e9_manifest" in sources[0].read_text(encoding="utf-8")
    assert "verify_e9_manifest" in sources[1].read_text(encoding="utf-8")
