"""Aggregate Applied Round1 run JSONs, verify frozen manifest/config, gates.

Applied Round1 tests the dense-teacher latent JEPA method on the existing
skills_v24 train-derived stratified split (arith + date, 360 frozen eval rows
per family). No holdout/mix or skills_v26 file is opened.

Gates (pre-registered in docs/JEPA_APPLIED_ROUND1_PREREG.md):
  G0 integrity/leakage: manifest/source/eval SHAs, split counts, configs,
     counts, rows, teacher-latent SHA equality per seed.
  G1 dense anchor learns: rolece_dense exact >= .50 and extraction >= .95 per
     family.
  G2 JEPA-specific gain: rolejepa_final - rolece_final >= .10 per family, or
     combined gap >= .10 with each family gap >= -.02; ceiling rule if
     rolece_final family mean >= .90.
  G3 vs token LM: rolejepa_final - tokenlm >= .10 per family, or combined gap
     >= .10 with each family gap >= 0.
  G4 health: rolejepa_final collapse effective_rank >= 3.0,
     energy_fraction >= .05, extraction >= .95 per family.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))

import jepa_applied_round1_skill_fallback as r1  # noqa: E402

EXPECTED_EVAL_SHA = (
    "1d54792e24df5cfad3b76d8d9faf52b39de85275878b5ed67c08a626162e1624")
EXPECTED_MANIFEST_SHA = (
    "aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2")
EXPECTED_MANIFEST_REL = "research/jepa_applied_round1_eval_manifest.json"
EXPECTED_INPUT_SHAS = dict(r1.SOURCE_SHAS_EXPECTED)
MODELS = r1.MODELS
SEEDS = r1.SEEDS
FAMILIES = r1.FAMILIES
STEPS = 3500
EXPECTED_CONFIG = {
    "steps": r1.DEFAULT_STEPS,
    "batch": r1.DEFAULT_BATCH,
    "dim": r1.DEFAULT_DIM,
    "heads": r1.DEFAULT_HEADS,
    "layers": r1.DEFAULT_LAYERS,
    "ff": r1.DEFAULT_FF,
    "hidden": r1.DEFAULT_HIDDEN,
    "dec_hidden": r1.DEFAULT_DEC_HIDDEN,
    "max_seq": r1.DEFAULT_MAX_SEQ,
    "max_answer_tokens": r1.DEFAULT_MAX_ANSWER_TOKENS,
    "lr": r1.DEFAULT_LR,
    "warmup_steps": r1.DEFAULT_WARMUP_STEPS,
    "min_lr_ratio": r1.DEFAULT_MIN_LR_RATIO,
    "weight_decay": r1.DEFAULT_WEIGHT_DECAY,
    "grad_clip": r1.DEFAULT_GRAD_CLIP,
    "ema_decay": r1.DEFAULT_EMA_DECAY,
    "sigreg_weight": r1.DEFAULT_SIGREG_WEIGHT,
    "jepa_weight": r1.DEFAULT_JEPA_WEIGHT,
    "jepa_target": r1.DEFAULT_JEPA_TARGET,
    "tie_embeddings": r1.DEFAULT_TIE_EMBEDDINGS,
    "schedule": r1.SCHEDULE,
    "train_sampling": r1.TRAIN_SAMPLING,
    "date_sample_fraction": r1.DATE_SAMPLE_FRACTION,
    "eval_batch": r1.EVAL_BATCH,
}
EXPECTED_CONFIG["steps"] = STEPS
EXPECTED_PARAMS = {
    "rolece_dense": 1290752,
    "rolejepa_final": 1340256,
    "rolece_final": 1290752,
    "tokenlm": 973280,
}
EXPECTED_COUNTS = {
    "arith_source": 2400,
    "arith_train": 1680, "arith_dev": 360, "arith_eval": 360,
    "date_source": 2400,
    "date_train": 1680, "date_dev": 360, "date_eval": 360,
}
EVAL_TOTAL = 360
STEPS = 3500
EVAL_TEMPLATE_COUNTS = {}
for (_family, _template), (_train, _dev, _eval) in sorted(
        r1.EXPECTED_TEMPLATE_COUNTS.items()):
    EVAL_TEMPLATE_COUNTS.setdefault(_family, {})[_template] = _eval


def verify_manifest(path=None):
    path = Path(path) if path else r1.EVAL_MANIFEST_PATH
    problems = []
    if not path.exists():
        return None, [f"missing eval manifest {path}"]
    try:
        raw = path.read_bytes()
        data = json.loads(raw.decode("utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, [f"unreadable eval manifest {path}: {exc}"]
    if r1.sha256_bytes(raw) != EXPECTED_MANIFEST_SHA:
        problems.append(
            f"manifest file sha {r1.sha256_bytes(raw)} != "
            f"{EXPECTED_MANIFEST_SHA}")
    if data.get("round") != 1:
        problems.append(f"manifest round {data.get('round')} != 1")
    if data.get("split_version") != r1.SPLIT_VERSION:
        problems.append(
            f"manifest split_version {data.get('split_version')} != "
            f"{r1.SPLIT_VERSION}")
    if data.get("split_seed") != r1.SPLIT_SEED:
        problems.append(
            f"manifest split_seed {data.get('split_seed')} != "
            f"{r1.SPLIT_SEED}")
    if data.get("split_fractions") != r1.SPLIT_FRACTIONS:
        problems.append("manifest split_fractions mismatch")
    if data.get("eval_sha256") != EXPECTED_EVAL_SHA:
        problems.append(
            f"manifest eval sha {data.get('eval_sha256')} != "
            f"{EXPECTED_EVAL_SHA}")
    input_shas = data.get("input_shas", {})
    for key, want in EXPECTED_INPUT_SHAS.items():
        got = input_shas.get(key)
        if got != want:
            problems.append(f"manifest input sha {key}={got} != {want}")
    if set(input_shas) != set(EXPECTED_INPUT_SHAS):
        problems.append(
            f"manifest input_shas keys {sorted(input_shas)} != "
            f"{sorted(EXPECTED_INPUT_SHAS)}")
    counts = data.get("counts", {})
    for key, want in EXPECTED_COUNTS.items():
        if counts.get(key) != want:
            problems.append(
                f"manifest count {key}={counts.get(key)} != {want}")
    templates = data.get("templates", {})
    for family in FAMILIES:
        for split in r1.SPLITS:
            key = f"{family}_{split}"
            expected_tpl = {}
            for (fam, tpl), values in r1.EXPECTED_TEMPLATE_COUNTS.items():
                if fam != family:
                    continue
                expected_tpl[tpl] = values[r1.SPLITS.index(split)]
            if templates.get(key) != dict(sorted(expected_tpl.items())):
                problems.append(
                    f"manifest templates {key} mismatch: "
                    f"{templates.get(key)} != {expected_tpl}")
    tokenizer = data.get("tokenizer", {})
    for key, want in (
            ("sha256", EXPECTED_INPUT_SHAS["tokenizer"]),
            ("vocab", r1.VOCAB_SIZE),
            ("mask_token_id", r1.MASK_ID),
            ("pad_token_id", r1.PAD_ID),
            ("bos_token_id", r1.BOS_ID),
            ("eos_token_id", r1.EOS_ID)):
        if tokenizer.get(key) != want:
            problems.append(
                f"manifest tokenizer {key}={tokenizer.get(key)} != {want}")
    audit = data.get("split_audit", {})
    if audit.get("normalized_prompt_overlap") != 0:
        problems.append(
            f"manifest split audit overlap "
            f"{audit.get('normalized_prompt_overlap')}")
    if audit.get("id_overlap") != 0:
        problems.append(
            f"manifest split audit id overlap {audit.get('id_overlap')}")
    for key, got in audit.get("normalized_prompt_overlap_pairs", {}).items():
        if got != 0:
            problems.append(f"manifest split audit overlap {key}={got}")
    for key, got in audit.get("id_overlap_pairs", {}).items():
        if got != 0:
            problems.append(f"manifest split audit id overlap {key}={got}")
    if audit.get("jaccard", 0.0) != 0.0:
        problems.append(f"manifest split audit jaccard {audit.get('jaccard')}")
    coverage = audit.get("strata_coverage_matched", {})
    if not coverage or not all(coverage.values()):
        problems.append("manifest split audit strata coverage not matched")
    expected_matched = audit.get("expected_template_counts_matched", {})
    if (not expected_matched
            or len(expected_matched) != len(r1.EXPECTED_TEMPLATE_COUNTS)
            or not all(expected_matched.values())):
        problems.append(
            "manifest split audit expected template counts not matched")
    return data, problems


def _check_family_bucket(bucket, family, path):
    problems = []
    if not isinstance(bucket, dict):
        return [f"missing family {family} in {path}"]
    for field in ("exact", "total", "exact_rate", "extracted",
                  "extraction_rate", "verifier_pass", "verifier_pass_rate",
                  "by_template", "rows"):
        if field not in bucket:
            problems.append(f"missing {family}.{field} in {path}")
    if bucket.get("total") != EVAL_TOTAL:
        problems.append(
            f"{family} total {bucket.get('total')} != {EVAL_TOTAL} in {path}")
    rows = bucket.get("rows", [])
    if len(rows) != bucket.get("total"):
        problems.append(f"{family} rows count mismatch in {path}")
    by_template = bucket.get("by_template", {})
    expected_templates = EVAL_TEMPLATE_COUNTS.get(family, {})
    if set(by_template) != set(expected_templates):
        problems.append(
            f"{family} templates {sorted(by_template)} != "
            f"{sorted(expected_templates)} in {path}")
    tpl_total = sum(int(v.get("total", 0)) for v in by_template.values())
    if tpl_total != bucket.get("total"):
        problems.append(f"{family} template total mismatch in {path}")
    for template, want in expected_templates.items():
        got = by_template.get(template, {}).get("total")
        if got != want:
            problems.append(
                f"{family} template {template} total {got} != {want} in "
                f"{path}")
    if rows:
        row_passed = sum(1 for row in rows if row.get("passed"))
        row_extracted = sum(1 for row in rows if row.get("extracted"))
        if row_passed != bucket.get("exact"):
            problems.append(f"{family} row passed sum != exact in {path}")
        if row_extracted != bucket.get("extracted"):
            problems.append(
                f"{family} row extracted sum != extracted in {path}")
        if len({row.get("id") for row in rows}) != len(rows):
            problems.append(f"{family} duplicate row ids in {path}")
        row_tpl = {}
        for row in rows:
            tpl = row.get("template")
            row_tpl[tpl] = row_tpl.get(tpl, 0) + 1
        for template, want in expected_templates.items():
            if row_tpl.get(template, 0) != want:
                problems.append(
                    f"{family} row template {template} count "
                    f"{row_tpl.get(template, 0)} != {want} in {path}")
    if bucket.get("total"):
        exact_rate = round(bucket["exact"] / bucket["total"], 4)
        extract_rate = round(bucket["extracted"] / bucket["total"], 4)
        verifier_rate = round(
            bucket.get("verifier_pass", -1) / bucket["total"], 4)
        if bucket.get("exact_rate") != exact_rate:
            problems.append(f"{family} exact_rate mismatch in {path}")
        if bucket.get("extraction_rate") != extract_rate:
            problems.append(f"{family} extraction_rate mismatch in {path}")
        if bucket.get("verifier_pass_rate") != verifier_rate:
            problems.append(f"{family} verifier_pass_rate mismatch in {path}")
    return problems


def load_runs(artifacts):
    runs, problems = {}, []
    for model in MODELS:
        runs[model] = {}
        for seed in SEEDS:
            path = Path(artifacts) / f"run_{model}_s{seed}.json"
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
            if data.get("round") != 1:
                problems.append(f"round {data.get('round')} != 1 in {path}")
            if data.get("eval_sha256") != EXPECTED_EVAL_SHA:
                problems.append(
                    f"eval sha mismatch in {path}: "
                    f"{data.get('eval_sha256')}")
            for key, want in EXPECTED_CONFIG.items():
                if data.get(key) != want:
                    problems.append(
                        f"config {key}={data.get(key)} != {want} in {path}")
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
            if data.get("split_version") != r1.SPLIT_VERSION:
                problems.append(f"split_version mismatch in {path}")
            if data.get("split_seed") != r1.SPLIT_SEED:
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
    models = summary["models"]

    def family_mean(model, family, metric="exact"):
        return float(models[model]["families"][family][metric]["mean"])

    def combined_mean(model, metric="exact"):
        return float(models[model]["combined"][metric]["mean"])

    g0 = bool(summary.get("integrity_ok", True))
    ceiling_families = [
        family for family in FAMILIES
        if family_mean("rolece_final", family) >= 0.90]
    ceiling = {
        "threshold": 0.90,
        "triggered": bool(ceiling_families),
        "families": ceiling_families,
        "rule": (
            "if rolece_final family mean >= .90, that family's G2 is "
            "uninformative and outcome is NO-GO/INCONCLUSIVE; no eval "
            "tuning"),
    }

    g1_exact = {family: family_mean("rolece_dense", family)
                for family in FAMILIES}
    g1_extract = {family: family_mean("rolece_dense", family,
                                      "extraction_rate")
                  for family in FAMILIES}
    g1 = bool(
        all(value >= 0.50 for value in g1_exact.values())
        and all(value >= 0.95 for value in g1_extract.values()))

    g2_family_gaps = {
        family: round(
            family_mean("rolejepa_final", family)
            - family_mean("rolece_final", family), 4)
        for family in FAMILIES
    }
    g2_combined_gap = round(
        combined_mean("rolejepa_final")
        - combined_mean("rolece_final"), 4)
    g2_each = all(gap >= 0.10 for gap in g2_family_gaps.values())
    g2_combined = bool(
        g2_combined_gap >= 0.10
        and all(gap >= -0.02 for gap in g2_family_gaps.values()))
    g2 = bool((g2_each or g2_combined) and not ceiling_families)

    g3_family_gaps = {
        family: round(
            family_mean("rolejepa_final", family)
            - family_mean("tokenlm", family), 4)
        for family in FAMILIES
    }
    g3_combined_gap = round(
        combined_mean("rolejepa_final")
        - combined_mean("tokenlm"), 4)
    g3_each = all(gap >= 0.10 for gap in g3_family_gaps.values())
    g3_combined = bool(
        g3_combined_gap >= 0.10
        and all(gap >= 0.0 for gap in g3_family_gaps.values()))
    g3 = bool(g3_each or g3_combined)

    collapse = models["rolejepa_final"].get("collapse_mean") or {}
    g4_collapse = bool(
        float(collapse.get("effective_rank", 0.0)) >= 3.0
        and float(collapse.get("energy_fraction", 0.0)) >= 0.05)
    g4_extraction = {
        family: family_mean("rolejepa_final", family, "extraction_rate")
        for family in FAMILIES
    }
    g4 = bool(
        g4_collapse
        and all(value >= 0.95 for value in g4_extraction.values()))

    gates = {"G0": g0, "G1": g1, "G2": g2, "G3": g3, "G4": g4}
    if all(gates.values()):
        outcome = "PASS"
    elif g0 and g1 and g2:
        outcome = "PARTIAL"
    else:
        outcome = "NO-GO"
    details = {
        "G0": {"integrity_ok": g0},
        "G1": {"exact": g1_exact, "extraction_rate": g1_extract},
        "G2": {
            "family_gaps": g2_family_gaps,
            "combined_gap": g2_combined_gap,
            "each_family_rule": g2_each,
            "combined_rule": g2_combined,
            "ceiling_triggered": bool(ceiling_families),
        },
        "G3": {
            "family_gaps": g3_family_gaps,
            "combined_gap": g3_combined_gap,
            "each_family_rule": g3_each,
            "combined_rule": g3_combined,
        },
        "G4": {
            "collapse": collapse,
            "effective_rank": collapse.get("effective_rank"),
            "energy_fraction": collapse.get("energy_fraction"),
            "collapse_ok": g4_collapse,
            "extraction_rate": g4_extraction,
            "extraction_ok": all(value >= 0.95
                                 for value in g4_extraction.values()),
        },
        "ceiling_rule": ceiling,
    }
    return gates, outcome, details


def frozen_baselines(eval_by_family):
    out = {
        "method": (
            "deterministic trivial baselines on frozen train-derived eval "
            "split (no holdout files)"),
        "families": {},
    }
    for family in FAMILIES:
        examples = eval_by_family[family]
        total = len(examples)
        answers = [ex["final"] for ex in examples]
        counts = {}
        for answer in answers:
            counts[answer] = counts.get(answer, 0) + 1
        majority_answer, majority_count = sorted(
            counts.items(), key=lambda item: (-item[1], item[0]))[0]
        bucket = {
            "n": total,
            "majority": {
                "answer": majority_answer,
                "exact": majority_count,
                "exact_rate": round(majority_count / total, 4),
            },
        }
        if family == "date":
            pattern = re.compile(r"\d{4}-\d{2}-\d{2}")
            hits = 0
            for ex in examples:
                match = pattern.search(ex["prompt"])
                if match and match.group(0) == ex["final"]:
                    hits += 1
            bucket["copy_prompt_date"] = {
                "exact": hits,
                "exact_rate": round(hits / total, 4),
            }
        else:
            for name, picker in (
                    ("copy_first_prompt_integer",
                     lambda nums: nums[0] if nums else None),
                    ("copy_last_prompt_integer",
                     lambda nums: nums[-1] if nums else None)):
                hits = 0
                for ex in examples:
                    nums = re.findall(r"-?\d+", ex["prompt"])
                    picked = picker(nums)
                    if picked is not None and ex["check"]["value"] == int(picked):
                        hits += 1
                bucket[name] = {
                    "exact": hits,
                    "exact_rate": round(hits / total, 4),
                }
        out["families"][family] = bucket
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--manifest", default=str(r1.EVAL_MANIFEST_PATH))
    parser.add_argument("--data-dir", default=str(r1.DATA_DIR))
    args = parser.parse_args(argv)

    manifest, manifest_problems = verify_manifest(args.manifest)
    runs, run_problems = load_runs(args.artifacts)
    problems = list(manifest_problems) + list(run_problems)
    summary = {
        "prereg": "docs/JEPA_APPLIED_ROUND2_PREREG.md",
        "eval_sha256": EXPECTED_EVAL_SHA,
        "manifest": EXPECTED_MANIFEST_REL,
        "manifest_sha256": EXPECTED_MANIFEST_SHA,
        "models": {},
        "problems": problems,
        "integrity_ok": not problems,
        "baselines": {},
    }
    eval_by_family = None
    if not problems:
        try:
            raw_splits, source_shas, eval_by_family = (
                r1.verify_manifest_against_data(
                    manifest, Path(args.data_dir)))
            recomputed = r1.canonical_eval_sha(eval_by_family)
            if recomputed != EXPECTED_EVAL_SHA:
                problems.append(
                    f"recomputed eval sha {recomputed} != "
                    f"{EXPECTED_EVAL_SHA}")
            for key, want in EXPECTED_INPUT_SHAS.items():
                if source_shas.get(key, want) != want:
                    problems.append(
                        f"source input sha {key}={source_shas.get(key)} "
                        f"!= {want}")
        except Exception as exc:  # noqa: BLE001
            problems.append(f"frozen eval verification failed: {exc}")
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
    summary["outcome"] = outcome
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(
        (json.dumps(summary, indent=2, ensure_ascii=False) + "\n").encode(
            "utf-8"))
    print(json.dumps({
        "gates": gates, "outcome": outcome,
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
