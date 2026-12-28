"""Aggregate Round12 run JSONs, verify frozen eval/config/input SHAs, gates.

Mirrors the Round10 aggregate style with the Candidate A applied gates:
G1 dense-anchor learnability + extraction, G2 JEPA vs final-CE control with
ceiling rule, G3 JEPA vs matched token LM, G4 non-collapse + extraction.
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

import jepa_round12_skill_executor as r12  # noqa: E402

EXPECTED_EVAL_SHA = (
    "b087df4e9dae25c711b4411c089d3282164689a96db7f03684cbbbf6ecbde586")
EXPECTED_MANIFEST_REL = "research/jepa_round12_eval_manifest.json"
EXPECTED_INPUT_SHAS = {
    "skills_v24_manifest":
        "670692cd30550ba775d25ab5ea2f1dc361642b59aad94140740b37836b8783cf",
    "arith_train":
        "96da686ebcb130345ed22a1bdca0722da2903b789b0c88cc5f0b04c0c5359509",
    "date_train":
        "2a6792e68a405eb414726804334abe25d66c02d6717c6361088afc3c1bd052c8",
    "arith_holdout":
        "9e628f3be428969d70ed6c18dfb58504c5c3e4fe4f9dbb7c0331bc2c9bd28d38",
    "date_holdout":
        "950598196bd8b46376075811d6ffe8869aadb9b1b1be86e3434e946b73a9cc42",
    "tokenizer":
        "158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339",
}
MODELS = r12.MODELS
SEEDS = r12.SEEDS
FAMILIES = r12.FAMILIES
EXPECTED_CONFIG = {
    "steps": 800,
    "batch": 64,
    "dim": 64,
    "heads": 4,
    "layers": 2,
    "ff": 192,
    "hidden": 192,
    "dec_hidden": 128,
    "max_seq": 128,
    "max_answer_tokens": 12,
    "lr": 1e-3,
    "ema_decay": 0.99,
    "sigreg_weight": 0.1,
    "schedule": "fixed_steps",
    "train_sampling": r12.TRAIN_SAMPLING,
    "eval_batch": r12.EVAL_BATCH,
}
EXPECTED_COUNTS = {
    "arith_train": 2400, "date_train": 2400,
    "arith_holdout": 100, "date_holdout": 100,
}
HOLDOUT_TOTAL = 100


def verify_manifest(path=None):
    path = Path(path) if path else r12.EVAL_MANIFEST_PATH
    problems = []
    if not path.exists():
        return None, [f"missing eval manifest {path}"]
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("eval_sha256") != EXPECTED_EVAL_SHA:
        problems.append(
            f"manifest eval sha {data.get('eval_sha256')} != "
            f"{EXPECTED_EVAL_SHA}")
    input_shas = data.get("input_shas", {})
    for key, want in EXPECTED_INPUT_SHAS.items():
        got = input_shas.get(key)
        if got != want:
            problems.append(f"manifest input sha {key}={got} != {want}")
    counts = data.get("counts", {})
    for key, want in EXPECTED_COUNTS.items():
        if counts.get(key) != want:
            problems.append(
                f"manifest count {key}={counts.get(key)} != {want}")
    tokenizer = data.get("tokenizer", {})
    for key, want in (
            ("sha256", EXPECTED_INPUT_SHAS["tokenizer"]),
            ("vocab", r12.VOCAB_SIZE),
            ("mask_token_id", r12.MASK_ID),
            ("pad_token_id", r12.PAD_ID),
            ("bos_token_id", r12.BOS_ID),
            ("eos_token_id", r12.EOS_ID)):
        if tokenizer.get(key) != want:
            problems.append(
                f"manifest tokenizer {key}={tokenizer.get(key)} != {want}")
    audit = data.get("split_audit", {})
    if audit.get("normalized_prompt_overlap") != 0:
        problems.append(
            f"manifest split audit overlap {audit.get('normalized_prompt_overlap')}")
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
                    if bucket.get("total") != HOLDOUT_TOTAL:
                        problems.append(
                            f"{family} total {bucket.get('total')} != "
                            f"{HOLDOUT_TOTAL} in {path}")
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
            extracted = [runs[model][seed]["families"][family]
                         ["extraction_rate"] for seed in SEEDS]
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
            "uninformative and outcome is NO-GO/INCONCLUSIVE; no holdout "
            "tuning"),
    }

    g1_exact = {family: family_mean("rolece_dense", family)
                for family in FAMILIES}
    g1_extract = {family: family_mean("rolece_dense", family,
                                      "extraction_rate")
                  for family in FAMILIES}
    g1 = bool(
        all(value >= 0.70 for value in g1_exact.values())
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
        float(collapse.get("effective_rank", 0.0)) >= 8.0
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


def frozen_baselines(holdout_by_family):
    out = {
        "method": "deterministic trivial baselines on frozen holdout rows",
        "families": {},
        "historical_references": {
            "source": "docs/V24_EXPERIMENT_LOG.md (reference only; not tuned)",
            "v11b_s23": {"arith": "3/100", "date": "4/100"},
            "v24_A": {"arith": "86/100", "date": "1/100"},
            "v24_AB": {"arith": "89/100", "date": "15/100"},
        },
    }
    for family in FAMILIES:
        examples = holdout_by_family[family]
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
    parser.add_argument("--manifest", default=str(r12.EVAL_MANIFEST_PATH))
    parser.add_argument("--data-dir", default=str(r12.DATA_DIR))
    args = parser.parse_args(argv)

    manifest, manifest_problems = verify_manifest(args.manifest)
    runs, run_problems = load_runs(args.artifacts)
    problems = list(manifest_problems) + list(run_problems)
    summary = {
        "prereg": "docs/JEPA_ROUND12_PREREG.md",
        "eval_sha256": EXPECTED_EVAL_SHA,
        "manifest": EXPECTED_MANIFEST_REL,
        "models": {},
        "problems": problems,
        "baselines": {},
    }
    holdout_by_family = None
    if not problems:
        try:
            tokenizer = r12.load_tokenizer(Path(args.data_dir))
            holdout_by_family, holdout_shas = r12.load_holdout_examples(
                Path(args.data_dir), tokenizer)
            recomputed = r12.canonical_eval_sha(holdout_by_family)
            if recomputed != EXPECTED_EVAL_SHA:
                problems.append(
                    f"recomputed holdout sha {recomputed} != "
                    f"{EXPECTED_EVAL_SHA}")
            for key in ("arith_holdout", "date_holdout",
                        "skills_v24_manifest"):
                if holdout_shas.get(key) != EXPECTED_INPUT_SHAS[key]:
                    problems.append(
                        f"holdout input sha {key}={holdout_shas.get(key)} "
                        f"!= {EXPECTED_INPUT_SHAS[key]}")
        except Exception as exc:  # noqa: BLE001
            problems.append(f"holdout verification failed: {exc}")
    summary["problems"] = problems
    if problems:
        print(json.dumps(summary, indent=2))
        return 1
    summary["baselines"] = frozen_baselines(holdout_by_family)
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
