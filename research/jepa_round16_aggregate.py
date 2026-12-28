"""Aggregate Round16 skill-trace run JSONs, verify frozen manifest/config, gates.

Round16 tests the dense-teacher latent JEPA method across TWO generated
families (arith + date) on fresh deterministic sources with a 70/15/15
train/dev/eval split per family (no skills_v24 data/mix/holdout files opened).
Gates mirror the pre-registered comparison:
G1 dense-anchor learnability + extraction per family, G2 JEPA vs final-CE
control per family with combined/ceiling rule, G3 JEPA vs matched token LM,
G4 non-collapse + extraction.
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

import jepa_round16_state_latent as r16  # noqa: E402

EXPECTED_EVAL_SHA = (
    "13e3d71fb2468935bf998b7b57fdba821e741dce93058f1acd2d0b70bfe592e4")
EXPECTED_MANIFEST_REL = "research/jepa_round16_eval_manifest.json"
EXPECTED_INPUT_SHAS = dict(r16.SOURCE_SHAS_EXPECTED)
MODELS = r16.MODELS
SEEDS = r16.SEEDS
FAMILIES = r16.FAMILIES
EXPECTED_CONFIG = {
    "steps": r16.DEFAULT_STEPS,
    "batch": r16.DEFAULT_BATCH,
    "dim": r16.DEFAULT_DIM,
    "heads": r16.DEFAULT_HEADS,
    "layers": r16.DEFAULT_LAYERS,
    "ff": r16.DEFAULT_FF,
    "hidden": r16.DEFAULT_HIDDEN,
    "dec_hidden": r16.DEFAULT_DEC_HIDDEN,
    "max_seq": r16.DEFAULT_MAX_SEQ,
    "max_answer_tokens": r16.DEFAULT_MAX_ANSWER_TOKENS,
    "lr": r16.DEFAULT_LR,
    "warmup_steps": r16.DEFAULT_WARMUP_STEPS,
    "min_lr_ratio": r16.DEFAULT_MIN_LR_RATIO,
    "weight_decay": r16.DEFAULT_WEIGHT_DECAY,
    "grad_clip": r16.DEFAULT_GRAD_CLIP,
    "ema_decay": r16.DEFAULT_EMA_DECAY,
    "sigreg_weight": r16.DEFAULT_SIGREG_WEIGHT,
    "jepa_weight": r16.DEFAULT_JEPA_WEIGHT,
    "jepa_target": r16.DEFAULT_JEPA_TARGET,
    "tie_embeddings": r16.DEFAULT_TIE_EMBEDDINGS,
    "schedule": r16.SCHEDULE,
    "train_sampling": r16.TRAIN_SAMPLING,
    "date_sample_fraction": r16.DATE_SAMPLE_FRACTION,
    "eval_batch": r16.EVAL_BATCH,
}
EXPECTED_COUNTS = {
    "arith_source": r16.GEN_SOURCE_ROWS_PER_FAMILY,
    "arith_train": 4200, "arith_dev": 900, "arith_eval": 900,
    "date_source": r16.GEN_SOURCE_ROWS_PER_FAMILY,
    "date_train": 4200, "date_dev": 900, "date_eval": 900,
}
EVAL_TOTAL = 900


def verify_manifest(path=None):
    path = Path(path) if path else r16.EVAL_MANIFEST_PATH
    problems = []
    if not path.exists():
        return None, [f"missing eval manifest {path}"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, [f"unreadable eval manifest {path}: {exc}"]
    if data.get("round") != 16:
        problems.append(f"manifest round {data.get('round')} != 16")
    if data.get("split_version") != r16.SPLIT_VERSION:
        problems.append(
            f"manifest split_version {data.get('split_version')} != "
            f"{r16.SPLIT_VERSION}")
    if data.get("split_seed") != r16.SPLIT_SEED:
        problems.append(
            f"manifest split_seed {data.get('split_seed')} != "
            f"{r16.SPLIT_SEED}")
    if data.get("split_fractions") != r16.SPLIT_FRACTIONS:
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
    tokenizer = data.get("tokenizer", {})
    for key, want in (
            ("sha256", EXPECTED_INPUT_SHAS["tokenizer"]),
            ("vocab", r16.VOCAB_SIZE),
            ("mask_token_id", r16.MASK_ID),
            ("pad_token_id", r16.PAD_ID),
            ("bos_token_id", r16.BOS_ID),
            ("eos_token_id", r16.EOS_ID)):
        if tokenizer.get(key) != want:
            problems.append(
                f"manifest tokenizer {key}={tokenizer.get(key)} != {want}")
    audit = data.get("split_audit", {})
    if audit.get("normalized_prompt_overlap") != 0:
        problems.append(
            f"manifest split audit overlap "
            f"{audit.get('normalized_prompt_overlap')}")
    for key, got in audit.get("normalized_prompt_overlap_pairs", {}).items():
        if got != 0:
            problems.append(f"manifest split audit overlap {key}={got}")
    if audit.get("jaccard", 0.0) != 0.0:
        problems.append(f"manifest split audit jaccard {audit.get('jaccard')}")
    coverage = audit.get("strata_coverage_matched", {})
    if not coverage or not all(coverage.values()):
        problems.append("manifest split audit strata coverage not matched")
    return data, problems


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
            if data.get("split_version") != r16.SPLIT_VERSION:
                problems.append(f"split_version mismatch in {path}")
            if data.get("split_seed") != r16.SPLIT_SEED:
                problems.append(f"split_seed mismatch in {path}")
            input_shas = data.get("input_shas", {})
            for key, want in EXPECTED_INPUT_SHAS.items():
                if input_shas.get(key) != want:
                    problems.append(
                        f"input sha {key}={input_shas.get(key)} != {want} "
                        f"in {path}")
            if data.get("tokenizer_sha256") != EXPECTED_INPUT_SHAS["tokenizer"]:
                problems.append(f"tokenizer sha mismatch in {path}")
            families = data.get("families")
            if not isinstance(families, dict):
                problems.append(f"missing families dict in {path}")
            else:
                for family in FAMILIES:
                    bucket = families.get(family)
                    if not isinstance(bucket, dict):
                        problems.append(f"missing family {family} in {path}")
                        continue
                    for field in ("exact", "total", "exact_rate",
                                  "extracted", "extraction_rate",
                                  "by_template", "rows"):
                        if field not in bucket:
                            problems.append(
                                f"missing {family}.{field} in {path}")
                    if bucket.get("total") != EVAL_TOTAL:
                        problems.append(
                            f"{family} total {bucket.get('total')} != "
                            f"{EVAL_TOTAL} in {path}")
                    rows = bucket.get("rows", [])
                    if len(rows) != bucket.get("total"):
                        problems.append(
                            f"{family} rows count mismatch in {path}")
                    by_template = bucket.get("by_template", {})
                    tpl_total = sum(int(v.get("total", 0))
                                    for v in by_template.values())
                    if tpl_total != bucket.get("total"):
                        problems.append(
                            f"{family} template total mismatch in {path}")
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
            dense_sha = dense.get("saved_train_latents_sha256", "")
            teacher_sha = jepa.get("teacher_latents_sha256", "")
            if not dense_sha:
                problems.append(
                    f"missing saved_train_latents_sha256 for rolece_dense seed {seed}")
            if not teacher_sha:
                problems.append(
                    f"missing teacher_latents_sha256 for rolejepa_final seed {seed}")
            if dense_sha and teacher_sha and dense_sha != teacher_sha:
                problems.append(
                    f"teacher latents sha mismatch seed {seed}: "
                    f"{teacher_sha} != {dense_sha}")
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

    gates = {"G1": g1, "G2": g2, "G3": g3, "G4": g4}
    if all(gates.values()):
        outcome = "PASS"
    elif g1 and g2:
        outcome = "PARTIAL"
    else:
        outcome = "NO-GO"
    details = {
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
    parser.add_argument("--manifest", default=str(r16.EVAL_MANIFEST_PATH))
    parser.add_argument("--data-dir", default=str(r16.DATA_DIR))
    args = parser.parse_args(argv)

    manifest, manifest_problems = verify_manifest(args.manifest)
    runs, run_problems = load_runs(args.artifacts)
    problems = list(manifest_problems) + list(run_problems)
    summary = {
        "prereg": "docs/JEPA_ROUND16_PREREG.md",
        "eval_sha256": EXPECTED_EVAL_SHA,
        "manifest": EXPECTED_MANIFEST_REL,
        "models": {},
        "problems": problems,
        "baselines": {},
    }
    eval_by_family = None
    if not problems:
        try:
            raw_splits, source_shas, eval_by_family = (
                r16.verify_manifest_against_data(
                    manifest, Path(args.data_dir)))
            recomputed = r16.canonical_eval_sha(eval_by_family)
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
