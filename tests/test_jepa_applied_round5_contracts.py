"""CPU contract tests for Applied Round5 train-only augmentation + aggregate."""
from __future__ import annotations

import copy
import json
import random
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))

import jepa_applied_round1_skill_fallback as r1  # noqa: E402
import jepa_applied_round2_aggregate as r2agg  # noqa: E402
import jepa_applied_round5_skill_fallback as r5  # noqa: E402
import jepa_applied_round5_aggregate as r5agg  # noqa: E402
import skill_acquisition_v24 as v24  # noqa: E402

DATA = ROOT / "data"
MANIFEST = ROOT / "research" / "jepa_applied_round1_eval_manifest.json"


@pytest.fixture(scope="module")
def setup():
    data_dir = DATA
    tokenizer = r1.load_tokenizer(data_dir)
    raw_splits, source_shas = r1.load_split_data(
        data_dir, tokenizer, expected_source_shas=r1.SOURCE_SHAS_EXPECTED)
    return data_dir, tokenizer, raw_splits, source_shas


@pytest.fixture(scope="module")
def raw_aug(setup):
    _, _, raw_splits, _ = setup
    return r5.generate_raw_augmentation(raw_splits)


def test_generator_deterministic_manifest_and_zero_overlap(setup, raw_aug):
    _, _, raw_splits, _ = setup
    raw_aug2 = r5.generate_raw_augmentation(raw_splits)
    assert raw_aug == raw_aug2
    assert len(raw_aug["arith"]) == 10000
    assert len(raw_aug["date"]) == 10000
    assert len({r["id"] for r in raw_aug["arith"]}) == 10000
    assert len({r["id"] for r in raw_aug["date"]}) == 10000
    assert len({r["prompt"] for r in raw_aug["arith"]}) == 10000
    assert len({r["prompt"] for r in raw_aug["date"]}) == 10000
    manifest, file_sha = r5.load_aug_manifest()
    assert file_sha == r5.EXPECTED_AUG_MANIFEST_SHA
    assert file_sha == r5agg.EXPECTED_AUG_MANIFEST_SHA
    r5.verify_augmentation(manifest, raw_aug, raw_splits, 10000, 10000)
    assert manifest["arith_count"] == 10000
    assert manifest["date_count"] == 10000
    assert manifest["canonical_sha256"] == r5agg.EXPECTED_AUG_CANONICAL_SHA
    assert manifest["rows_sha256"] == r5agg.EXPECTED_AUG_ROWS_SHA
    assert manifest["template_counts"]["arith"] == {
        f"a{i}": 1250 for i in range(1, 9)}
    assert manifest["template_counts"]["date"] == {
        "d1": 4200, "d2": 4200, "d3": 800, "d4": 800}
    assert manifest["bucket_counts"] == {
        "arith": {"std": 8000, "ext": 2000},
        "date": {"natural": 10000}}
    assert manifest["arith_bucket_template_counts"]["std"] == {
        f"a{i}": 1000 for i in range(1, 9)}
    assert manifest["arith_bucket_template_counts"]["ext"] == {
        f"a{i}": 250 for i in range(1, 9)}
    assert manifest["unique_prompt_counts"] == {
        "arith": 10000, "date": 10000}
    assert all(v == 0 for v in manifest["source_prompt_overlap"].values())
    assert all(v == 0 for v in manifest["dev_eval_prompt_overlap"].values())
    assert manifest["date_pool_size"] == 244
    assert not (set(manifest["date_pool"]) & set(v24.HOLDOUT_DATES))

    source = {
        split: {
            family: {r1.normalize_prompt(r["prompt"])
                     for r in raw_splits[split][family]}
            for family in r1.FAMILIES}
        for split in ("train", "dev", "eval")}
    all_source = set().union(*source["train"].values(),
                             *source["dev"].values(),
                             *source["eval"].values())
    for family in r1.FAMILIES:
        prompts = {r1.normalize_prompt(r["prompt"])
                   for r in raw_aug[family]}
        assert len(prompts) == 10000
        assert not (prompts & all_source)
        dev_eval = source["dev"][family] | source["eval"][family]
        assert not (prompts & dev_eval)
    # Augmented rows are disjoint from each other across buckets/families.
    assert len({r1.normalize_prompt(r["prompt"])
                for f in r1.FAMILIES for r in raw_aug[f]}) == 20000


def test_arith_standard_ranges_match_v24_and_extended_ranges(raw_aug):
    for template in r5.ARITH_TEMPLATES:
        for seed in range(50):
            assert (r5.arith_train_ranges(
                template, random.Random(seed), r5.ARITH_STD_RANGES)
                == v24.arith_train(template, random.Random(seed)))
    ext_seen = False
    for row in raw_aug["arith"]:
        nums = [int(x) for x in re.findall(r"\d+", row["prompt"])[:3]]
        assert len(nums) == 3
        a, b, c = nums
        if row["bucket"] == "std":
            assert 4 <= a <= 24 and 3 <= b <= 19 and 2 <= c <= 40
        else:
            assert row["bucket"] == "ext"
            assert 4 <= a <= 30 and 3 <= b <= 24 and 2 <= c <= 60
            if a > 24 or b > 19 or c > 40:
                ext_seen = True
    assert ext_seen
    assert sum(1 for r in raw_aug["arith"] if r["bucket"] == "ext") == 2000


def test_augmented_train_examples_parse_and_unique_ids(setup, raw_aug):
    _, tokenizer, raw_splits, _ = setup
    train, n_orig, n_aug = r5.build_train_examples(
        raw_splits, tokenizer, raw_aug)
    assert n_orig == 3360 and n_aug == 20000 and len(train) == 23360
    ids = [ex["id"] for ex in train]
    assert len(set(ids)) == len(ids)
    assert sum(1 for ex in train if ex["skill"] == "arith") == 1680 + 10000
    assert sum(1 for ex in train if ex["skill"] == "date") == 1680 + 10000
    source_ids = {r["id"] for split in ("train", "dev", "eval")
                  for fam in r1.FAMILIES for r in raw_splits[split][fam]}
    aug_ids = {i for i in ids if i.startswith(("arith-aug-", "date-aug-"))}
    assert len(aug_ids) == 20000
    assert not (aug_ids & source_ids)


def test_manifest_tamper_rejection(setup, raw_aug):
    _, _, raw_splits, _ = setup
    manifest, _ = r5.load_aug_manifest()
    bad = copy.deepcopy(manifest)
    bad["canonical_sha256"] = "0" * 64
    with pytest.raises(SystemExit, match="canonical sha mismatch"):
        r5.verify_augmentation(bad, raw_aug, raw_splits, 10000, 10000)
    bad = copy.deepcopy(manifest)
    bad["rows_sha256"]["arith"] = "0" * 64
    with pytest.raises(SystemExit, match="rows sha mismatch"):
        r5.verify_augmentation(bad, raw_aug, raw_splits, 10000, 10000)
    bad = copy.deepcopy(manifest)
    bad["source_prompt_overlap"]["date"] = 1
    with pytest.raises(SystemExit, match="leakage|overlap"):
        r5.verify_augmentation(bad, raw_aug, raw_splits, 10000, 10000)
    with pytest.raises(ValueError):
        r5.generate_raw_augmentation(raw_splits, n_arith=9999, n_date=10000)


def test_frozen_constants_and_unchanged_gate_code():
    assert r5.EXPECTED_EVAL_SHA == (
        "1d54792e24df5cfad3b76d8d9faf52b39de85275878b5ed67c08a626162e1624")
    assert r5.EXPECTED_EVAL_MANIFEST_SHA == (
        "aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2")
    assert r5agg.EXPECTED_EVAL_SHA == r5.EXPECTED_EVAL_SHA
    assert r5agg.EXPECTED_MANIFEST_SHA == r5.EXPECTED_EVAL_MANIFEST_SHA
    assert r5agg.STEPS == 32000
    assert r5agg.EXPECTED_CONFIG["steps"] == 32000
    assert r5agg.EXPECTED_CONFIG["dim"] == 128
    assert r5agg.ROUND == 5
    assert r5agg.EXPECTED_PARAMS == {
        "rolece_dense": 1725952, "rolejepa_final": 1791872,
        "rolece_final": 1725952, "tokenlm": 1330304}
    assert r5.ROUND5_STEPS == 32000 and r5.ROUND5_DIM == 128
    assert r5agg.compute_gates is r2agg.compute_gates
    assert r5agg.summarize_runs is r2agg.summarize_runs
    assert r5agg.EXPECTED_AUG_MANIFEST_SHA == (
        "f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2")
    assert r5agg.EXPECTED_AUG_CANONICAL_SHA == (
        "992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c")


def _fake_bucket(family: str, exact_count: int,
                 extraction_count: int = 360) -> dict:
    templates = r5agg.EVAL_TEMPLATE_COUNTS[family]
    row_templates = []
    for template, count in sorted(templates.items()):
        row_templates.extend([template] * count)
    assert len(row_templates) == 360
    rows = []
    by_template = {
        template: {"exact": 0, "total": 0, "extracted": 0,
                   "verifier_pass": 0}
        for template in templates
    }
    for index, template in enumerate(row_templates):
        passed = index < exact_count
        extracted = index < extraction_count
        rows.append({
            "id": f"{family}-row-{index:04d}",
            "template": template,
            "prompt": f"prompt-{family}-{index}",
            "expected": "1",
            "output": "1",
            "final": "1",
            "passed": passed,
            "extracted": extracted,
        })
        bucket = by_template[template]
        bucket["total"] += 1
        bucket["exact"] += int(passed)
        bucket["extracted"] += int(extracted)
        bucket["verifier_pass"] += int(extracted)
    for bucket in by_template.values():
        bucket["exact_rate"] = round(bucket["exact"] / bucket["total"], 4)
        bucket["extraction_rate"] = round(
            bucket["extracted"] / bucket["total"], 4)
        bucket["verifier_pass_rate"] = bucket["extraction_rate"]
    return {
        "exact": exact_count,
        "total": 360,
        "exact_rate": round(exact_count / 360, 4),
        "extracted": extraction_count,
        "extraction_rate": round(extraction_count / 360, 4),
        "verifier_pass": extraction_count,
        "verifier_pass_rate": round(extraction_count / 360, 4),
        "by_template": by_template,
        "rows": rows,
    }


def _fake_run(model: str, seed: int,
              exact_counts: dict | None = None) -> dict:
    if exact_counts is None:
        exact_counts = {
            "rolece_dense": {"arith": 252, "date": 252},
            "rolejepa_final": {"arith": 300, "date": 300},
            "rolece_final": {"arith": 180, "date": 180},
            "tokenlm": {"arith": 72, "date": 72},
        }[model]
    return {
        "round": 5,
        "model": model,
        "seed": seed,
        **r5agg.EXPECTED_CONFIG,
        "diagnostic": False,
        "frozen_eval": True,
        "eval_split": "eval",
        "split_version": r1.SPLIT_VERSION,
        "split_seed": r1.SPLIT_SEED,
        "eval_sha256": r5agg.EXPECTED_EVAL_SHA,
        "eval_manifest": r5agg.EXPECTED_MANIFEST_REL,
        "eval_manifest_sha256": r5agg.EXPECTED_MANIFEST_SHA,
        "input_shas": dict(r5agg.EXPECTED_INPUT_SHAS),
        "tokenizer_sha256": r5agg.EXPECTED_INPUT_SHAS["tokenizer"],
        "params": r5agg.EXPECTED_PARAMS[model],
        "trainable": r5agg.EXPECTED_PARAMS[model],
        "param_breakdown": {"trainable": {}, "frozen": {}},
        "device": "cpu",
        "load_seconds": 0.1,
        "seconds": 1.0,
        "saved_train_latents_sha256": (
            "a" * 64 if model == "rolece_dense" else ""),
        "teacher_latents_sha256": (
            "a" * 64 if model == "rolejepa_final" else ""),
        "saved_model_sha256": "",
        "last_loss_parts": {"ce": 1.0},
        "train_log": [],
        "augmentation": {
            "version": r5agg.AUG_VERSION,
            "manifest_sha256": r5agg.EXPECTED_AUG_MANIFEST_SHA,
            "canonical_sha256": r5agg.EXPECTED_AUG_CANONICAL_SHA,
            "rows_sha256": dict(r5agg.EXPECTED_AUG_ROWS_SHA),
            **r5agg.EXPECTED_AUG_COUNTS,
            "date_template_rows": dict(
                r5agg.EXPECTED_AUG_DATE_TEMPLATE_ROWS),
        },
        "families": {
            family: _fake_bucket(family, exact_counts[family])
            for family in r1.FAMILIES
        },
        "collapse": (
            None if model == "tokenlm" else
            {"effective_rank": 12.0, "energy_fraction": 0.5,
             "mean_cosine": 0.1}),
    }


def _write_fake_artifacts(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    for model in r1.MODELS:
        for seed in r1.SEEDS:
            (path / f"run_{model}_s{seed}.json").write_bytes(
                (json.dumps(_fake_run(model, seed)) + "\n").encode("utf-8"))


def test_aggregate_load_runs_and_main_synthetic(tmp_path):
    art = tmp_path / "artifacts"
    _write_fake_artifacts(art)
    runs, problems = r5agg.load_runs(art)
    assert problems == []
    assert set(runs) == set(r1.MODELS)

    # Frozen steps/round/augmentation provenance are enforced.
    path = art / "run_rolece_dense_s0.json"
    original = json.loads(path.read_text(encoding="utf-8"))
    for field, value in (("round", 4), ("steps", 16000), ("dim", 96)):
        bad = copy.deepcopy(original)
        bad[field] = value
        path.write_text(json.dumps(bad), encoding="utf-8")
        _, probs = r5agg.load_runs(art)
        assert probs
    bad = copy.deepcopy(original)
    bad["augmentation"]["manifest_sha256"] = "0" * 64
    path.write_text(json.dumps(bad), encoding="utf-8")
    _, probs = r5agg.load_runs(art)
    assert probs
    path.write_text(json.dumps(original), encoding="utf-8")

    out = tmp_path / "summary.json"
    rc = r5agg.main([
        "--artifacts", str(art), "--out", str(out),
        "--manifest", str(MANIFEST), "--data-dir", str(DATA)])
    assert rc == 0
    summary = json.loads(out.read_text(encoding="utf-8"))
    assert summary["integrity_ok"] is True
    assert summary["problems"] == []
    assert summary["round"] == 5
    assert summary["aug_manifest_sha256"] == r5agg.EXPECTED_AUG_MANIFEST_SHA
    assert summary["gates"] == {
        "G0": True, "G1": True, "G2": True, "G3": True, "G4": True}
    assert summary["outcome"] == "PASS"


def _synthetic_summary(exact, extraction=None, collapse=None,
                       integrity_ok=True):
    models = {}
    for model in r1.MODELS:
        families = {}
        for family in r1.FAMILIES:
            value = exact[model][family]
            ext = (1.0 if extraction is None
                   else extraction[model][family])
            families[family] = {
                "exact": {"mean": value},
                "extraction_rate": {"mean": ext},
                "verifier_pass_rate": {"mean": ext},
            }
        combined_exact = sum(
            exact[model][f] for f in r1.FAMILIES) / len(r1.FAMILIES)
        combined_ext = sum(
            (1.0 if extraction is None else extraction[model][f])
            for f in r1.FAMILIES) / len(r1.FAMILIES)
        models[model] = {
            "families": families,
            "combined": {
                "exact": {"mean": combined_exact},
                "extraction_rate": {"mean": combined_ext},
                "verifier_pass_rate": {"mean": combined_ext},
            },
            "collapse_mean": (
                None if model == "tokenlm" else
                (collapse or {"effective_rank": 10.0,
                              "energy_fraction": 0.8,
                              "mean_cosine": 0.1})),
        }
    return {"integrity_ok": integrity_ok, "models": models}


def _base_exact():
    return {
        "rolece_dense": {"arith": 0.55, "date": 0.55},
        "rolejepa_final": {"arith": 0.70, "date": 0.70},
        "rolece_final": {"arith": 0.55, "date": 0.55},
        "tokenlm": {"arith": 0.10, "date": 0.10},
    }


def test_aggregate_gate_logic_synthetic():
    # All gates true -> PASS.
    gates, outcome, _ = r5agg.compute_gates(_synthetic_summary(_base_exact()))
    assert gates == {"G0": True, "G1": True, "G2": True, "G3": True,
                     "G4": True}
    assert outcome == "PASS"

    # G1 fails if either family dense exact < .50 or extraction < .95.
    exact = _base_exact()
    exact["rolece_dense"]["date"] = 0.49
    gates, outcome, _ = r5agg.compute_gates(_synthetic_summary(exact))
    assert gates["G1"] is False and outcome == "NO-GO"
    extraction = {m: {"arith": 1.0, "date": 1.0} for m in r1.MODELS}
    extraction["rolece_dense"]["arith"] = 0.94
    gates, outcome, _ = r5agg.compute_gates(
        _synthetic_summary(_base_exact(), extraction=extraction))
    assert gates["G1"] is False and outcome == "NO-GO"

    # G0 integrity false -> NO-GO regardless of accuracies.
    gates, outcome, _ = r5agg.compute_gates(
        _synthetic_summary(_base_exact(), integrity_ok=False))
    assert gates["G0"] is False and outcome == "NO-GO"

    # G2 combined rule: combined gap >= .10 and each family >= -.02.
    exact = _base_exact()
    exact["rolece_final"] = {"arith": 0.50, "date": 0.60}
    exact["rolejepa_final"] = {"arith": 0.72, "date": 0.59}
    gates, outcome, details = r5agg.compute_gates(_synthetic_summary(exact))
    assert gates["G2"] is True
    assert details["G2"]["combined_rule"] is True
    assert details["G2"]["each_family_rule"] is False
    # Date gap below -.02 fails combined rule.
    exact["rolejepa_final"]["date"] = 0.57
    gates, _, _ = r5agg.compute_gates(_synthetic_summary(exact))
    assert gates["G2"] is False

    # Ceiling rule: rolece_final family mean >= .90 -> G2 false.
    exact = _base_exact()
    exact["rolece_final"]["date"] = 0.90
    exact["rolejepa_final"]["date"] = 0.99
    gates, outcome, details = r5agg.compute_gates(_synthetic_summary(exact))
    assert gates["G2"] is False
    assert details["G2"]["ceiling_triggered"] is True
    assert outcome == "NO-GO"

    # G3: rolejepa_final vs tokenlm each-family/combined rule.
    exact = _base_exact()
    exact["tokenlm"] = {"arith": 0.61, "date": 0.61}
    gates, outcome, _ = r5agg.compute_gates(_synthetic_summary(exact))
    assert gates["G3"] is False and outcome == "PARTIAL"
    exact["tokenlm"] = {"arith": 0.60, "date": 0.10}
    exact["rolejepa_final"] = {"arith": 0.71, "date": 0.70}
    gates, _, details = r5agg.compute_gates(_synthetic_summary(exact))
    assert gates["G3"] is True
    assert details["G3"]["combined_rule"] is True

    # G4: collapse thresholds effective_rank >= 3.0, energy >= .05.
    gates, outcome, _ = r5agg.compute_gates(_synthetic_summary(
        _base_exact(),
        collapse={"effective_rank": 2.9, "energy_fraction": 0.8,
                  "mean_cosine": 0.1}))
    assert gates["G4"] is False and outcome == "PARTIAL"
    gates, _, _ = r5agg.compute_gates(_synthetic_summary(
        _base_exact(),
        collapse={"effective_rank": 10.0, "energy_fraction": 0.04,
                  "mean_cosine": 0.1}))
    assert gates["G4"] is False
    extraction = {m: {"arith": 1.0, "date": 1.0} for m in r1.MODELS}
    extraction["rolejepa_final"]["date"] = 0.94
    gates, _, _ = r5agg.compute_gates(
        _synthetic_summary(_base_exact(), extraction=extraction))
    assert gates["G4"] is False
