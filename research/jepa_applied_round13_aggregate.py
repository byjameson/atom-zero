"""Aggregate Applied Round13 run JSONs, verify frozen E9 manifest/config, gates.

Round13 single-variable branch: ``rolejepa_final`` uses the validated Round8
non-residual baseline (same-step teacher target) with the single frozen change
``jepa_target`` teacher -> teacher_direct (identity alignment ``pred_t = h_t``;
the training-only 2-layer predictor MLP with 65,920 params is removed, so
rolejepa_final total 1,725,952 params). ``jepa_weight`` returns to the Round8
baseline 2.0, ``jepa_aux_nonfinal_weight=1.0``, sigreg .1 unchanged; residual
is absent/false and no ``jepa_predictor`` is built. Everything else
(dim=128, steps=32000, data/augmentation, seeds 27,28,29) is frozen.
Reuses the frozen Round2 gate helpers (``compute_gates`` for G0/G1/G3/G4,
``_check_family_bucket``, ``frozen_baselines``) and frozen Round1 eval helpers,
but uses the fresh frozen E9 eval manifest and the same strict G2 rule as
Round10/Round8: G2 passes only if the each-family gap
(``rolejepa_final - rolece_final``) is >= .10 on BOTH arith and date (and the
ceiling rule is not triggered). Combined-only passes are recorded but do not
pass G2; outcome is PASS iff all G0-G4 true, PARTIAL iff G0+G1+strict-G2 true
but G3 or G4 fails, else NO-GO.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))

import jepa_applied_round1_skill_fallback as r1  # noqa: E802
import jepa_applied_round2_aggregate as r2agg  # noqa: E802
import jepa_applied_round13_eval as r13eval  # noqa: E802

ROUND = 13
SEEDS = (27, 28, 29)
STEPS = 32000
EXPECTED_EVAL_SHA = r13eval.EXPECTED_E9_CANONICAL_SHA
EXPECTED_MANIFEST_SHA = r13eval.EXPECTED_E9_MANIFEST_SHA
EXPECTED_MANIFEST_REL = r13eval.E9_MANIFEST_REL
EXPECTED_SPLIT_VERSION = r13eval.E9_SPLIT_VERSION
EXPECTED_SPLIT_SEED = r13eval.E9_SEED
EXPECTED_INPUT_SHAS = dict(r2agg.EXPECTED_INPUT_SHAS)
MODELS = r1.MODELS
FAMILIES = r1.FAMILIES
EVAL_TOTAL = r2agg.EVAL_TOTAL
EVAL_TEMPLATE_COUNTS = r2agg.EVAL_TEMPLATE_COUNTS
EXPECTED_PARAMS = {
    "rolece_dense": 1725952,
    "rolejepa_final": 1725952,
    "rolece_final": 1725952,
    "tokenlm": 1330304,
}
EXPECTED_CONFIG = dict(r2agg.EXPECTED_CONFIG)
EXPECTED_CONFIG["steps"] = STEPS
EXPECTED_CONFIG["dim"] = 128
EXPECTED_CONFIG["jepa_target"] = "teacher_direct"
EXPECTED_CONFIG["jepa_aux_nonfinal_weight"] = 1.0
EXPECTED_CONFIG["jepa_weight"] = 2.0
EXPECTED_COUNTS = dict(r2agg.EXPECTED_COUNTS)

AUG_VERSION = "skills_v24_train_aug_round3_v1"
EXPECTED_AUG_MANIFEST_SHA = (
    "f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2")
EXPECTED_AUG_CANONICAL_SHA = (
    "992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c")
EXPECTED_AUG_ROWS_SHA = {
    "arith": "10e7a4627de3a048711db4063c3fa2519a8f18e9cdf4e54686f618ecbcf09274",
    "date": "c1afa276c67e4f4d164b0945c2f12a4b8244a7d948b4153ae8030c5df8193473",
}
EXPECTED_AUG_COUNTS = {
    "original_train_rows": 3360,
    "augmented_rows": 20000,
    "total_train_rows": 23360,
    "arith_rows": 11680,
    "date_rows": 11680,
    "arith_std_rows": 8000,
    "arith_ext_rows": 2000,
}
EXPECTED_AUG_DATE_TEMPLATE_ROWS = {
    "d1": 4200, "d2": 4200, "d3": 800, "d4": 800}

_check_family_bucket = r2agg._check_family_bucket
frozen_baselines = r2agg.frozen_baselines


def verify_manifest(path=None):
    """Verify the frozen E9 manifest file/fields (fast structural check)."""
    path = Path(path) if path else r13eval.E9_MANIFEST_PATH
    problems = []
    if not path.exists():
        return None, [f"missing E9 eval manifest {path}"]
    try:
        raw = path.read_bytes()
        data = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, [f"unreadable E9 eval manifest {path}: {exc}"]
    manifest_sha = r1.sha256_bytes(raw.replace(b"\r\n", b"\n"))
    if manifest_sha != EXPECTED_MANIFEST_SHA:
        problems.append(
            f"E9 manifest file sha {manifest_sha} != "
            f"{EXPECTED_MANIFEST_SHA}")
    if data.get("round") != 13:
        problems.append(f"E9 manifest round {data.get('round')} != 13")
    if data.get("name") != "jepa_applied_round13_eval":
        problems.append(f"E9 manifest name {data.get('name')!r} mismatch")
    if data.get("split_version") != EXPECTED_SPLIT_VERSION:
        problems.append(
            f"E9 manifest split_version {data.get('split_version')} != "
            f"{EXPECTED_SPLIT_VERSION}")
    if int(data.get("split_seed", -1)) != EXPECTED_SPLIT_SEED:
        problems.append(
            f"E9 manifest split_seed {data.get('split_seed')} != "
            f"{EXPECTED_SPLIT_SEED}")
    if data.get("eval_sha256") != EXPECTED_EVAL_SHA:
        problems.append(
            f"E9 manifest eval sha {data.get('eval_sha256')} != "
            f"{EXPECTED_EVAL_SHA}")
    if data.get("canonical_eval_sha256") != EXPECTED_EVAL_SHA:
        problems.append("E9 manifest canonical_eval_sha256 mismatch")
    input_shas = data.get("input_shas", {})
    if set(input_shas) != set(EXPECTED_INPUT_SHAS):
        problems.append(
            f"E9 manifest input_shas keys {sorted(input_shas)} != "
            f"{sorted(EXPECTED_INPUT_SHAS)}")
    for key, want in EXPECTED_INPUT_SHAS.items():
        if input_shas.get(key) != want:
            problems.append(
                f"E9 manifest input sha {key}={input_shas.get(key)} != {want}")
    counts = data.get("counts", {})
    for key, want in EXPECTED_COUNTS.items():
        if counts.get(key) != want:
            problems.append(
                f"E9 manifest count {key}={counts.get(key)} != {want}")
    if counts.get("total") != r13eval.E9_TOTAL:
        problems.append(
            f"E9 manifest total {counts.get('total')} != {r13eval.E9_TOTAL}")
    templates = data.get("templates", {})
    for family in FAMILIES:
        key = f"{family}_eval"
        want = dict(r13eval.E9_FAMILY_TEMPLATE_QUOTAS[family])
        if templates.get(key) != want:
            problems.append(
                f"E9 manifest templates {key}={templates.get(key)} != {want}")
    audit = data.get("split_audit", {})
    for key in ("overlap_with_source_train_dev_eval",
                "overlap_with_round5_aug",
                "overlap_with_legacy_round5_eval",
                "overlap_with_product_e1_eval",
                "overlap_with_product_e2_eval",
                "overlap_with_product_e3_eval",
                "overlap_with_product_e4_eval",
                "overlap_with_product_e5_eval",
                "overlap_with_product_e6_eval",
                "overlap_with_product_e7_eval",
                "internal_prompt_overlap", "internal_id_overlap"):
        if audit.get(key) != 0:
            problems.append(f"E9 manifest split audit {key} != 0")
    if audit.get("product_e7_eval_rows") != 720:
        problems.append("E9 manifest split audit product_e7_eval_rows != 720")
    det = audit.get("deterministic", {})
    if det.get("ok") is not True or det.get("checked") != r13eval.E9_TOTAL \
            or det.get("deterministic_handled") != 0 \
            or det.get("route_mismatches") != 0:
        problems.append(f"E9 manifest deterministic audit mismatch: {det}")
    return data, problems


def load_runs(artifacts):
    runs, problems = {}, []
    artifacts = Path(artifacts)
    expected_run_files = {
        f"run_{model}_s{seed}.json" for model in MODELS for seed in SEEDS}
    if artifacts.exists():
        actual_run_files = {
            path.name for path in artifacts.glob("run_*.json")}
        for extra in sorted(actual_run_files - expected_run_files):
            problems.append(f"unexpected extra run file in artifacts: {extra}")
    else:
        problems.append(f"missing artifacts directory {artifacts}")
    for model in MODELS:
        runs[model] = {}
        for seed in SEEDS:
            path = artifacts / f"run_{model}_s{seed}.json"
            if not path.exists():
                problems.append(f"missing {path}")
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                problems.append(f"unreadable {path}: {exc}")
                continue
            if data.get("diagnostic") is not False:
                problems.append(f"non-final/diagnostic run in {path}")
            if data.get("frozen_eval") is not True:
                problems.append(f"run not marked frozen_eval in {path}")
            if data.get("round") != ROUND:
                problems.append(
                    f"round {data.get('round')} != {ROUND} in {path}")
            if data.get("eval_sha256") != EXPECTED_EVAL_SHA:
                problems.append(
                    f"eval sha mismatch in {path}: "
                    f"{data.get('eval_sha256')}")
            for key, want in EXPECTED_CONFIG.items():
                if data.get(key) != want:
                    problems.append(
                        f"config {key}={data.get(key)} != {want} in {path}")
            if data.get("jepa_predictor_residual", False) is not False:
                problems.append(
                    f"jepa_predictor_residual must be absent/false in {path}")
            if "jepa_predictor_layers" in data:
                problems.append(
                    f"unexpected jepa_predictor_layers key in {path}")
            if data.get("seed") != seed or data.get("model") != model:
                problems.append(f"model/seed mismatch in {path}")
            if data.get("eval_manifest") != EXPECTED_MANIFEST_REL:
                problems.append(
                    f"eval manifest {data.get('eval_manifest')} != "
                    f"{EXPECTED_MANIFEST_REL} in {path}")
            if data.get("eval_manifest_sha256") != EXPECTED_MANIFEST_SHA:
                problems.append(
                    f"eval manifest sha {data.get('eval_manifest_sha256')} "
                    f"!= {EXPECTED_MANIFEST_SHA} in {path}")
            if data.get("split_version") != EXPECTED_SPLIT_VERSION:
                problems.append(f"split_version mismatch in {path}")
            if data.get("split_seed") != EXPECTED_SPLIT_SEED:
                problems.append(f"split_seed mismatch in {path}")
            input_shas = data.get("input_shas", {})
            for key, want in EXPECTED_INPUT_SHAS.items():
                if input_shas.get(key) != want:
                    problems.append(
                        f"input sha {key}={input_shas.get(key)} != {want} "
                        f"in {path}")
            if data.get("tokenizer_sha256") != EXPECTED_INPUT_SHAS["tokenizer"]:
                problems.append(f"tokenizer sha mismatch in {path}")
            if data.get("params") != EXPECTED_PARAMS[model]:
                problems.append(
                    f"params {data.get('params')} != "
                    f"{EXPECTED_PARAMS[model]} in {path}")
            if data.get("trainable") != EXPECTED_PARAMS[model]:
                problems.append(
                    f"trainable {data.get('trainable')} != "
                    f"{EXPECTED_PARAMS[model]} in {path}")
            aug = data.get("augmentation")
            if not isinstance(aug, dict):
                problems.append(f"missing augmentation provenance in {path}")
            else:
                if aug.get("version") != AUG_VERSION:
                    problems.append(
                        f"augmentation version {aug.get('version')} != "
                        f"{AUG_VERSION} in {path}")
                if aug.get("manifest_sha256") != EXPECTED_AUG_MANIFEST_SHA:
                    problems.append(
                        f"augmentation manifest sha "
                        f"{aug.get('manifest_sha256')} != "
                        f"{EXPECTED_AUG_MANIFEST_SHA} in {path}")
                if aug.get("canonical_sha256") != EXPECTED_AUG_CANONICAL_SHA:
                    problems.append(
                        f"augmentation canonical sha "
                        f"{aug.get('canonical_sha256')} != "
                        f"{EXPECTED_AUG_CANONICAL_SHA} in {path}")
                if aug.get("rows_sha256") != EXPECTED_AUG_ROWS_SHA:
                    problems.append(
                        f"augmentation rows sha mismatch in {path}")
                for key, want in EXPECTED_AUG_COUNTS.items():
                    if aug.get(key) != want:
                        problems.append(
                            f"augmentation {key}={aug.get(key)} != {want} "
                            f"in {path}")
                if aug.get("date_template_rows") != \
                        EXPECTED_AUG_DATE_TEMPLATE_ROWS:
                    problems.append(
                        f"augmentation date template rows mismatch in {path}")
            families = data.get("families")
            if not isinstance(families, dict):
                problems.append(f"missing families dict in {path}")
            else:
                for family in FAMILIES:
                    problems.extend(_check_family_bucket(
                        families.get(family), family, path))
            if model != "tokenlm":
                collapse = data.get("collapse")
                if not isinstance(collapse, dict) or not all(
                        key in collapse for key in
                        ("effective_rank", "energy_fraction", "mean_cosine")):
                    problems.append(f"missing collapse metrics in {path}")
            runs[model][seed] = data
    if not problems:
        for seed in SEEDS:
            dense = runs["rolece_dense"].get(seed, {})
            jepa = runs["rolejepa_final"].get(seed, {})
            ce_final = runs["rolece_final"].get(seed, {})
            lm = runs["tokenlm"].get(seed, {})
            dense_sha = dense.get("saved_train_latents_sha256", "")
            teacher_sha = jepa.get("teacher_latents_sha256", "")
            if not dense_sha:
                problems.append(
                    f"missing saved_train_latents_sha256 for rolece_dense "
                    f"seed {seed}")
            if not teacher_sha:
                problems.append(
                    f"missing teacher_latents_sha256 for rolejepa_final "
                    f"seed {seed}")
            if dense_sha and teacher_sha and dense_sha != teacher_sha:
                problems.append(
                    f"teacher latents sha mismatch seed {seed}: "
                    f"{teacher_sha} != {dense_sha}")
            if dense.get("teacher_latents_sha256", ""):
                problems.append(
                    f"rolece_dense must not load teacher latents seed {seed}")
            if jepa.get("saved_train_latents_sha256", ""):
                problems.append(
                    f"rolejepa_final must not save teacher latents seed {seed}")
            for label, run in (("rolece_final", ce_final),
                               ("tokenlm", lm)):
                if run.get("saved_train_latents_sha256", ""):
                    problems.append(
                        f"{label} must not save teacher latents seed {seed}")
                if run.get("teacher_latents_sha256", ""):
                    problems.append(
                        f"{label} must not load teacher latents seed {seed}")
    return runs, problems


def _stat(values):
    rounded = [round(float(value), 4) for value in values]
    return {
        "mean": round(statistics.mean(rounded), 4),
        "seeds": rounded,
        "min": min(rounded),
        "max": max(rounded),
    }


def summarize_runs(runs):
    models = {}
    for model in MODELS:
        families = {}
        for family in FAMILIES:
            exact = [runs[model][seed]["families"][family]["exact_rate"]
                     for seed in SEEDS]
            extracted = [
                runs[model][seed]["families"][family]["extraction_rate"]
                for seed in SEEDS]
            verifier = [
                runs[model][seed]["families"][family].get(
                    "verifier_pass_rate", 0.0)
                for seed in SEEDS]
            templates = sorted({
                template
                for seed in SEEDS
                for template in runs[model][seed]["families"][family]
                .get("by_template", {})
            })
            by_template = {}
            for template in templates:
                template_exact = [
                    runs[model][seed]["families"][family]["by_template"]
                    .get(template, {}).get("exact_rate", 0.0)
                    for seed in SEEDS]
                template_extract = [
                    runs[model][seed]["families"][family]["by_template"]
                    .get(template, {}).get("extraction_rate", 0.0)
                    for seed in SEEDS]
                by_template[template] = {
                    "exact": _stat(template_exact),
                    "extraction_rate": _stat(template_extract),
                }
            families[family] = {
                "exact": _stat(exact),
                "extraction_rate": _stat(extracted),
                "verifier_pass_rate": _stat(verifier),
                "per_seed": {
                    str(seed): {
                        "exact_rate": runs[model][seed]["families"][family][
                            "exact_rate"],
                        "extraction_rate": runs[model][seed]["families"][
                            family]["extraction_rate"],
                        "verifier_pass_rate": runs[model][seed]["families"][
                            family].get("verifier_pass_rate", 0.0),
                    }
                    for seed in SEEDS
                },
                "by_template": by_template,
            }
        combined_exact = [
            statistics.mean(
                runs[model][seed]["families"][family]["exact_rate"]
                for family in FAMILIES)
            for seed in SEEDS]
        combined_extract = [
            statistics.mean(
                runs[model][seed]["families"][family]["extraction_rate"]
                for family in FAMILIES)
            for seed in SEEDS]
        combined_verifier = [
            statistics.mean(
                runs[model][seed]["families"][family].get(
                    "verifier_pass_rate", 0.0)
                for family in FAMILIES)
            for seed in SEEDS]
        collapses = [runs[model][seed].get("collapse")
                     for seed in SEEDS] if model != "tokenlm" else []
        collapse_mean = None
        if collapses and all(collapses):
            collapse_mean = {
                key: round(statistics.mean(
                    [float(c[key]) for c in collapses]), 4)
                for key in ("effective_rank", "energy_fraction",
                            "mean_cosine")
            }
        seconds = [float(runs[model][seed].get("seconds", 0.0))
                   for seed in SEEDS]
        models[model] = {
            "params": [runs[model][seed].get("params") for seed in SEEDS],
            "trainable": [runs[model][seed].get("trainable")
                          for seed in SEEDS],
            "seconds": [round(value, 1) for value in seconds],
            "seconds_mean": round(statistics.mean(seconds), 1),
            "families": families,
            "combined": {
                "exact": _stat(combined_exact),
                "extraction_rate": _stat(combined_extract),
                "verifier_pass_rate": _stat(combined_verifier),
            },
            "collapse_mean": collapse_mean,
            "collapse_seeds": collapses if model != "tokenlm" else None,
            "last_loss_parts": [
                runs[model][seed].get("last_loss_parts")
                for seed in SEEDS],
            "train_log": [runs[model][seed].get("train_log")
                          for seed in SEEDS],
        }
    return models


def compute_gates(summary):
    """Round2 G0/G1/G3/G4 rules + Round13 strict each-family G2."""
    gates, base_outcome, details = r2agg.compute_gates(summary)
    gates = dict(gates)
    g2_detail = details["G2"]
    each_rule = bool(g2_detail["each_family_rule"])
    combined_rule = bool(g2_detail["combined_rule"])
    ceiling = bool(g2_detail["ceiling_triggered"])
    strict = bool(each_rule and not ceiling)
    g2_detail["round13_strict"] = strict
    g2_detail["round13_rule"] = (
        "each-family gap (rolejepa_final - rolece_final) >= .10 on both "
        "arith and date, ceiling not triggered; combined-only fails")
    gates["G2"] = strict
    if all(gates.values()):
        outcome = "PASS"
    elif gates["G0"] and gates["G1"] and gates["G2"]:
        outcome = "PARTIAL"
    else:
        outcome = "NO-GO"
    details["G2"]["round13_strict"] = strict
    return gates, outcome, details


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--manifest", default=str(r13eval.E9_MANIFEST_PATH))
    parser.add_argument("--data-dir", default=str(r1.DATA_DIR))
    args = parser.parse_args(argv)

    manifest, manifest_problems = verify_manifest(args.manifest)
    runs, run_problems = load_runs(args.artifacts)
    problems = list(manifest_problems) + list(run_problems)
    summary = {
        "round": ROUND,
        "prereg": "docs/JEPA_APPLIED_ROUND13_PREREG.md",
        "eval_sha256": EXPECTED_EVAL_SHA,
        "manifest": EXPECTED_MANIFEST_REL,
        "manifest_sha256": EXPECTED_MANIFEST_SHA,
        "aug_manifest": "research/jepa_applied_round5_aug_manifest.json",
        "aug_manifest_sha256": EXPECTED_AUG_MANIFEST_SHA,
        "aug_canonical_sha256": EXPECTED_AUG_CANONICAL_SHA,
        "models": {},
        "problems": problems,
        "integrity_ok": not problems,
        "baselines": {},
    }
    eval_by_family = None
    if not problems:
        try:
            provenance = r13eval.verify_e9_manifest(
                manifest, Path(args.data_dir),
                expected_manifest_sha=EXPECTED_MANIFEST_SHA,
                expected_canonical_sha=EXPECTED_EVAL_SHA)
            eval_by_family = provenance["examples"]
            recomputed = provenance["canonical_eval_sha256"]
            if recomputed != EXPECTED_EVAL_SHA:
                problems.append(
                    f"recomputed E9 eval sha {recomputed} != "
                    f"{EXPECTED_EVAL_SHA}")
            for key, want in EXPECTED_INPUT_SHAS.items():
                got = provenance["source_shas"].get(key)
                if got != want:
                    problems.append(
                        f"source input sha {key}={got} != {want}")
        except Exception as exc:  # noqa: BLE001
            problems.append(f"frozen E9 eval verification failed: {exc}")
    summary["problems"] = problems
    summary["integrity_ok"] = not problems
    if problems:
        print(json.dumps(summary, indent=2))
        return 1
    summary["baselines"] = frozen_baselines(eval_by_family)
    summary["models"] = summarize_runs(runs)
    gates, outcome, details = compute_gates(summary)
    summary["gates"] = gates
    summary["gate_details"] = details
    summary["ceiling_rule"] = details["ceiling_rule"]
    summary["underlying_g2_rules"] = {
        "each_family_rule": details["G2"]["each_family_rule"],
        "combined_rule": details["G2"]["combined_rule"],
        "ceiling_triggered": details["G2"]["ceiling_triggered"],
        "round13_strict": details["G2"]["round13_strict"],
    }
    summary["round13_strict_g2"] = bool(gates["G2"])
    summary["outcome"] = outcome
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(
        (json.dumps(summary, indent=2, ensure_ascii=False) + "\n").encode(
            "utf-8"))
    print(json.dumps({
        "round": ROUND,
        "gates": gates, "outcome": outcome,
        "underlying_g2_rules": summary["underlying_g2_rules"],
        "ceiling": details["ceiling_rule"],
    }, indent=2))
    for model in MODELS:
        row = summary["models"][model]
        print(
            model,
            "params=", row["params"][0],
            "trainable=", row["trainable"][0],
            "seconds=", row["seconds_mean"],
            "exact=", {
                family: row["families"][family]["exact"]["mean"]
                for family in FAMILIES},
            "extraction=", {
                family: row["families"][family]["extraction_rate"]["mean"]
                for family in FAMILIES},
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
