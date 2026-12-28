"""Aggregate Applied Round5 run JSONs, verify frozen manifest/config, gates.

Reuses the frozen Round2 aggregate helpers (`summarize_runs`, `compute_gates`,
`frozen_baselines`, manifest/bucket verification) so the G0-G4 gate rules and
thresholds are byte-for-byte the same code as Round1/Round2/Round3/Round4. Only
the frozen run config/round checks differ:

  round == 5, steps == 32000, dim == 128, same EXPECTED_PARAMS as Round4; exact
  same frozen Round3 train-only augmentation manifest SHA (10,000 arith +
  10,000 date rows, 23,360 total train rows), unchanged frozen Round1 eval
  manifest SHA and canonical eval SHA."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))

import jepa_applied_round1_skill_fallback as r1  # noqa: E402
import jepa_applied_round2_aggregate as r2agg  # noqa: E402

ROUND = 5
STEPS = 32000
EXPECTED_EVAL_SHA = r2agg.EXPECTED_EVAL_SHA
EXPECTED_MANIFEST_SHA = r2agg.EXPECTED_MANIFEST_SHA
EXPECTED_MANIFEST_REL = r2agg.EXPECTED_MANIFEST_REL
EXPECTED_INPUT_SHAS = dict(r2agg.EXPECTED_INPUT_SHAS)
MODELS = r1.MODELS
SEEDS = r1.SEEDS
FAMILIES = r1.FAMILIES
EVAL_TOTAL = r2agg.EVAL_TOTAL
EVAL_TEMPLATE_COUNTS = r2agg.EVAL_TEMPLATE_COUNTS
EXPECTED_PARAMS = {
    "rolece_dense": 1725952,
    "rolejepa_final": 1791872,
    "rolece_final": 1725952,
    "tokenlm": 1330304,
}
EXPECTED_CONFIG = dict(r2agg.EXPECTED_CONFIG)
EXPECTED_CONFIG["steps"] = STEPS
EXPECTED_CONFIG["dim"] = 128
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

verify_manifest = r2agg.verify_manifest
_check_family_bucket = r2agg._check_family_bucket
summarize_runs = r2agg.summarize_runs
compute_gates = r2agg.compute_gates
frozen_baselines = r2agg.frozen_baselines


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
        "round": ROUND,
        "prereg": "docs/JEPA_APPLIED_ROUND5_PREREG.md",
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
