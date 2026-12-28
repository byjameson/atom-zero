"""Aggregate Applied Round16 run JSONs, verify frozen E12 manifest/config, gates.

Round16 freezes Candidate #2 soft outcome-distribution JEPA: ``rolejepa_final``
uses the existing 2-layer non-residual predictor MLP (65,920 params) as an
outcome head whose shared result decoder/tied readout emits full-vocab result
logits, distilled from the same-seed frozen dense teacher's per-step top-k
result-token logits (K=16, temperature 1.0) via temperature-scaled top-k
soft-CE over all valid (step, result-position) pairs.  Total ``rolejepa_final``
parameters = 1,791,872 (shared 1,725,952 + predictor 65,920, zero new params);
``rolece_final`` and ``rolece_dense`` 1,725,952; ``tokenlm`` 1,330,304.  Frozen
config: steps=32000, dim=128, ``jepa_target=soft_outcome``,
``jepa_weight=2.0``, ``sigreg_weight=0.1``, ``outcome_topk=16``,
``outcome_temperature=1.0``, ``outcome_loss=topk_soft_ce``, non-residual
predictor, fresh seeds 40-44, fresh frozen E12 split.

Reuses the frozen Round2 gate helpers (``compute_gates`` for G0/G1/G3/G4,
``_check_family_bucket``, ``frozen_baselines``) and frozen Round1 eval helpers,
with the fresh frozen E12 eval manifest and the same strict G2 rule as
Round10/Round13/Round14/Round15: G2 passes only if the each-family gap
(``rolejepa_final - rolece_final``) is >= .10 on BOTH arith and date (and the
ceiling rule is not triggered). Combined-only passes are recorded but do not
pass G2; outcome is PASS iff all G0-G4 true, PARTIAL iff G0+G1+strict-G2 true
but G3 or G4 fails, else NO-GO.  Top-k outcome target provenance is checked
fail-closed: ``rolece_dense`` must save ``saved_outcome_topk_sha256`` with the
expected metadata (K=16, tau=1.0, 23,360 examples, 35,040 step outcomes,
158,044 positions); ``rolejepa_final`` must consume the exact same per-seed
SHA and metadata; ``rolece_final``/``tokenlm`` must consume/save none.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))

import jepa_applied_round1_skill_fallback as r1  # noqa: E802
import jepa_applied_round2_aggregate as r2agg  # noqa: E802
import jepa_applied_round16_eval as r16eval  # noqa: E802

ROUND = 16
SEEDS = (40, 41, 42, 43, 44)
STEPS = 32000
EXPECTED_EVAL_SHA = r16eval.EXPECTED_E12_CANONICAL_SHA
EXPECTED_MANIFEST_SHA = r16eval.EXPECTED_E12_MANIFEST_SHA
EXPECTED_MANIFEST_REL = r16eval.E12_MANIFEST_REL
EXPECTED_SPLIT_VERSION = r16eval.E12_SPLIT_VERSION
EXPECTED_SPLIT_SEED = r16eval.E12_SEED
EXPECTED_INPUT_SHAS = dict(r2agg.EXPECTED_INPUT_SHAS)
MODELS = r1.MODELS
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
EXPECTED_CONFIG["jepa_target"] = "soft_outcome"
EXPECTED_CONFIG["jepa_weight"] = 2.0
EXPECTED_CONFIG["sigreg_weight"] = 0.1
EXPECTED_CONFIG["outcome_topk"] = 16
EXPECTED_CONFIG["outcome_temperature"] = 1.0
EXPECTED_CONFIG["outcome_loss"] = "topk_soft_ce"
EXPECTED_COUNTS = dict(r2agg.EXPECTED_COUNTS)

# rolejepa_final parameter breakdown: shared 1,725,952 + existing non-residual
# 2-layer predictor 65,920 = 1,791,872 (no new parameters vs Round14).
EXPECTED_JEPA_BREAKDOWN = {
    "jepa_predictor": 65920,
}
JEPA_LOSS_PART_KEYS = ("ce", "jepa", "sigreg")
EXPECTED_OUTCOME_IDS_SHA256 = (
    "063aafc524c5eecc37eeb366edaacf49b86c63f486eab8e2b588971d83b45fd1")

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
    """Verify the frozen E12 manifest file/fields (fast structural check)."""
    path = Path(path) if path else r16eval.E12_MANIFEST_PATH
    problems = []
    if not path.exists():
        return None, [f"missing E12 eval manifest {path}"]
    try:
        raw = path.read_bytes()
        data = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, [f"unreadable E12 eval manifest {path}: {exc}"]
    manifest_sha = r1.sha256_bytes(raw.replace(b"\r\n", b"\n"))
    if manifest_sha != EXPECTED_MANIFEST_SHA:
        problems.append(
            f"E12 manifest file sha {manifest_sha} != "
            f"{EXPECTED_MANIFEST_SHA}")
    if data.get("round") != ROUND:
        problems.append(f"E12 manifest round {data.get('round')} != {ROUND}")
    if data.get("name") != "jepa_applied_round16_eval":
        problems.append(f"E12 manifest name {data.get('name')!r} mismatch")
    if data.get("split_version") != EXPECTED_SPLIT_VERSION:
        problems.append(
            f"E12 manifest split_version {data.get('split_version')} != "
            f"{EXPECTED_SPLIT_VERSION}")
    if int(data.get("split_seed", -1)) != EXPECTED_SPLIT_SEED:
        problems.append(
            f"E12 manifest split_seed {data.get('split_seed')} != "
            f"{EXPECTED_SPLIT_SEED}")
    if data.get("eval_sha256") != EXPECTED_EVAL_SHA:
        problems.append(
            f"E12 manifest eval sha {data.get('eval_sha256')} != "
            f"{EXPECTED_EVAL_SHA}")
    if data.get("canonical_eval_sha256") != EXPECTED_EVAL_SHA:
        problems.append("E12 manifest canonical_eval_sha256 mismatch")
    input_shas = data.get("input_shas", {})
    if set(input_shas) != set(EXPECTED_INPUT_SHAS):
        problems.append(
            f"E12 manifest input_shas keys {sorted(input_shas)} != "
            f"{sorted(EXPECTED_INPUT_SHAS)}")
    for key, want in EXPECTED_INPUT_SHAS.items():
        if input_shas.get(key) != want:
            problems.append(
                f"E12 manifest input sha {key}={input_shas.get(key)} != {want}")
    counts = data.get("counts", {})
    for key, want in EXPECTED_COUNTS.items():
        if counts.get(key) != want:
            problems.append(
                f"E12 manifest count {key}={counts.get(key)} != {want}")
    if counts.get("total") != r16eval.E12_TOTAL:
        problems.append(
            f"E12 manifest total {counts.get('total')} != {r16eval.E12_TOTAL}")
    templates = data.get("templates", {})
    for family in FAMILIES:
        key = f"{family}_eval"
        want = dict(r16eval.E12_FAMILY_TEMPLATE_QUOTAS[family])
        if templates.get(key) != want:
            problems.append(
                f"E12 manifest templates {key}={templates.get(key)} != {want}")
    audit = data.get("split_audit", {})
    audit_keys = [
        "overlap_with_source_train_dev_eval",
        "overlap_with_round5_aug",
        "overlap_with_legacy_round5_eval",
        "internal_prompt_overlap",
        "internal_id_overlap",
    ]
    audit_keys += [f"overlap_with_product_e{i}_eval" for i in range(1, 12)]
    for key in audit_keys:
        if audit.get(key) != 0:
            problems.append(f"E12 manifest split audit {key} != 0")
    if audit.get("product_e10_eval_rows") != 720:
        problems.append("E12 manifest split audit product_e10_eval_rows != 720")
    if audit.get("product_e11_eval_rows") != 720:
        problems.append("E12 manifest split audit product_e11_eval_rows != 720")
    det = audit.get("deterministic", {})
    if det.get("ok") is not True or det.get("checked") != r16eval.E12_TOTAL \
            or det.get("deterministic_handled") != 0 \
            or det.get("route_mismatches") != 0:
        problems.append(f"E12 manifest deterministic audit mismatch: {det}")
    return data, problems


def _check_param_breakdown(data, model, path, problems):
    pb = data.get("param_breakdown")
    if not isinstance(pb, dict) or not isinstance(pb.get("trainable"), dict):
        problems.append(f"missing param_breakdown in {path}")
        return
    trainable = pb["trainable"]
    frozen = pb.get("frozen", {})
    if not isinstance(frozen, dict):
        problems.append(f"invalid param_breakdown frozen in {path}")
        return
    try:
        total = sum(int(v) for v in trainable.values()) + sum(
            int(v) for v in frozen.values())
    except (TypeError, ValueError):
        problems.append(f"non-integer param_breakdown in {path}")
        return
    if total != EXPECTED_PARAMS[model]:
        problems.append(
            f"param_breakdown total {total} != {EXPECTED_PARAMS[model]} "
            f"in {path}")
    jepa_keys = {str(k): v for k, v in trainable.items()
                 if str(k).startswith("jepa_")}
    if model == "rolejepa_final":
        for key, want in EXPECTED_JEPA_BREAKDOWN.items():
            if trainable.get(key) != want:
                problems.append(
                    f"jepa param breakdown {key}={trainable.get(key)} != "
                    f"{want} in {path}")
        if jepa_keys.get("jepa_predictor") != 65920:
            problems.append(f"jepa predictor params mismatch in {path}")
        unknown_jepa = set(jepa_keys) - set(EXPECTED_JEPA_BREAKDOWN)
        if unknown_jepa:
            problems.append(
                f"unexpected jepa param keys {sorted(unknown_jepa)} in {path}")
    else:
        if jepa_keys:
            problems.append(
                f"{model} must not have jepa params {sorted(jepa_keys)} "
                f"in {path}")
    if set(jepa_keys) != (set(EXPECTED_JEPA_BREAKDOWN)
                          if model == "rolejepa_final" else set()):
        problems.append(
            f"jepa param key set mismatch for {model} in {path}")


def _check_loss_parts(data, model, path, problems):
    parts = data.get("last_loss_parts")
    if not isinstance(parts, dict):
        problems.append(f"missing last_loss_parts in {path}")
        return
    if model == "rolejepa_final":
        for key in JEPA_LOSS_PART_KEYS:
            if key not in parts:
                problems.append(
                    f"rolejepa_final missing last_loss_parts {key} in {path}")
            else:
                try:
                    val = float(parts[key])
                except (TypeError, ValueError):
                    problems.append(
                        f"non-numeric last_loss_parts {key} in {path}")
                    continue
                if not math.isfinite(val) or val < 0.0:
                    problems.append(
                        f"invalid last_loss_parts {key}={val} in {path}")
        if "jepa_aux_nonfinal_weight" in data and \
                data.get("jepa_aux_nonfinal_weight") not in (0, 0.0):
            problems.append(
                f"stale jepa_aux_nonfinal_weight="
                f"{data.get('jepa_aux_nonfinal_weight')} != 0.0 in {path}")
        if "jepa_same" in parts or "jepa_rollout" in parts:
            problems.append(
                f"rolejepa_final must not emit Round15 rollout loss parts in "
                f"{path}")
    else:
        if any(str(key).startswith("jepa") for key in parts):
            problems.append(
                f"{model} must not emit jepa loss parts in {path}")
        if parts.get("ce") is None:
            problems.append(f"{model} missing ce loss part in {path}")


def _expected_outcome_topk_meta(seed):
    """Expected saved top-k target metadata for one seed.

    Target-file ``split_version``/``split_seed`` describe the frozen TRAIN
    split (``fb.SPLIT_VERSION`` / ``fb.SPLIT_SEED``), not the E12 evaluation
    split recorded in the run JSON.
    """
    return {
        "format": "jepa_candidate2_soft_outcome_topk_v1",
        "round": 16,
        "scheme": "jepa_applied_round16_soft_outcome",
        "model": "rolece_dense",
        "split_version": r2agg.r1.SPLIT_VERSION,
        "split_seed": r2agg.r1.SPLIT_SEED,
        "teacher_seed": int(seed),
        "outcome_loss": "topk_soft_ce",
        "topk": 16,
        "temperature": 1.0,
        "vocab_size": 8193,
        "example_count": 23360,
        "step_outcome_count": 35040,
        "result_position_count": 158044,
        "example_ids_sha256": EXPECTED_OUTCOME_IDS_SHA256,
    }


def _meta_without_checkpoint(meta):
    if not isinstance(meta, dict):
        return None
    return {k: v for k, v in meta.items()
            if k != "teacher_checkpoint_sha256"}


def _check_outcome_provenance(data, model, seed, path, problems):
    saved = str(data.get("saved_outcome_topk_sha256", "") or "")
    loaded = str(data.get("teacher_outcome_topk_sha256", "") or "")
    meta = data.get("outcome_topk_meta")
    want_meta = _expected_outcome_topk_meta(seed)
    model_sha = str(data.get("saved_model_sha256", "") or "")
    if not model_sha:
        problems.append(f"missing saved_model_sha256 in {path}")
    if model == "rolece_dense":
        if not saved:
            problems.append(
                f"missing saved_outcome_topk_sha256 for rolece_dense in {path}")
        if loaded:
            problems.append(
                f"rolece_dense must not load teacher_outcome_topk in {path}")
        if _meta_without_checkpoint(meta) != want_meta:
            problems.append(
                f"rolece_dense outcome_topk_meta mismatch in {path}: "
                f"{meta} != {want_meta}")
        if isinstance(meta, dict):
            ckpt = str(meta.get("teacher_checkpoint_sha256", "") or "")
            if ckpt != model_sha:
                problems.append(
                    f"rolece_dense target teacher_checkpoint_sha256 {ckpt} != "
                    f"saved_model_sha256 {model_sha} in {path}")
    elif model == "rolejepa_final":
        if saved:
            problems.append(
                f"rolejepa_final must not save outcome_topk in {path}")
        if not loaded:
            problems.append(
                f"missing teacher_outcome_topk_sha256 for rolejepa_final "
                f"in {path}")
        if _meta_without_checkpoint(meta) != want_meta:
            problems.append(
                f"rolejepa_final outcome_topk_meta mismatch in {path}: "
                f"{meta} != {want_meta}")
        if isinstance(meta, dict):
            ckpt = str(meta.get("teacher_checkpoint_sha256", "") or "")
            if not ckpt:
                problems.append(
                    f"rolejepa_final outcome_topk_meta missing "
                    f"teacher_checkpoint_sha256 in {path}")
    else:
        for label, value in (
                ("saved_outcome_topk_sha256", saved),
                ("teacher_outcome_topk_sha256", loaded)):
            if value:
                problems.append(
                    f"{model} must not consume/save outcome top-k targets "
                    f"({label}) in {path}")
        if meta is not None:
            problems.append(
                f"{model} must not carry outcome_topk_meta in {path}")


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
            if data.get("eval_canonical_sha256", EXPECTED_EVAL_SHA) != \
                    EXPECTED_EVAL_SHA:
                problems.append(
                    f"eval canonical sha mismatch in {path}: "
                    f"{data.get('eval_canonical_sha256')}")
            for key, want in EXPECTED_CONFIG.items():
                if data.get(key) != want:
                    problems.append(
                        f"config {key}={data.get(key)} != {want} in {path}")
            if data.get("jepa_predictor_residual", False) is not False:
                problems.append(
                    f"jepa_predictor_residual must be absent/false in {path}")
            if "jepa_aux_nonfinal_weight" in data and \
                    data.get("jepa_aux_nonfinal_weight") not in (0, 0.0):
                problems.append(
                    f"stale jepa_aux_nonfinal_weight="
                    f"{data.get('jepa_aux_nonfinal_weight')} in {path}")
            if data.get("seed") != seed or data.get("model") != model:
                problems.append(f"model/seed mismatch in {path}")
            if data.get("steps_configured") != STEPS or \
                    data.get("steps_completed") != STEPS:
                problems.append(
                    f"steps incomplete in {path}: configured="
                    f"{data.get('steps_configured')} completed="
                    f"{data.get('steps_completed')} expected={STEPS}")
            if data.get("scheme") != "jepa_applied_round16_soft_outcome":
                problems.append(f"scheme mismatch in {path}")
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
            _check_param_breakdown(data, model, path, problems)
            _check_loss_parts(data, model, path, problems)
            _check_outcome_provenance(data, model, seed, path, problems)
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
            dense_sha = dense.get("saved_outcome_topk_sha256", "")
            teacher_sha = jepa.get("teacher_outcome_topk_sha256", "")
            if not dense_sha:
                problems.append(
                    f"missing saved_outcome_topk_sha256 for rolece_dense "
                    f"seed {seed}")
            if not teacher_sha:
                problems.append(
                    f"missing teacher_outcome_topk_sha256 for rolejepa_final "
                    f"seed {seed}")
            if dense_sha and teacher_sha and dense_sha != teacher_sha:
                problems.append(
                    f"teacher outcome top-k sha mismatch seed {seed}: "
                    f"{teacher_sha} != {dense_sha}")
            if dense.get("outcome_topk_meta") != jepa.get(
                    "outcome_topk_meta"):
                problems.append(
                    f"outcome_topk_meta mismatch between dense and student "
                    f"seed {seed}")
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
    """Round2 G0/G1/G3/G4 rules + Round16 strict each-family G2."""
    gates, base_outcome, details = r2agg.compute_gates(summary)
    gates = dict(gates)
    g2_detail = details["G2"]
    each_rule = bool(g2_detail["each_family_rule"])
    combined_rule = bool(g2_detail["combined_rule"])
    ceiling = bool(g2_detail["ceiling_triggered"])
    strict = bool(each_rule and not ceiling)
    g2_detail["round16_strict"] = strict
    g2_detail["round16_rule"] = (
        "each-family gap (rolejepa_final - rolece_final) >= .10 on both "
        "arith and date, ceiling not triggered; combined-only fails")
    gates["G2"] = strict
    if all(gates.values()):
        outcome = "PASS"
    elif gates["G0"] and gates["G1"] and gates["G2"]:
        outcome = "PARTIAL"
    else:
        outcome = "NO-GO"
    details["G2"]["round16_strict"] = strict
    return gates, outcome, details


def _synthetic_runs(jepa_rates, ce_rates, dense_rates=(0.5, 0.5),
                    tokenlm_rates=(0.5, 0.5), collapse=None,
                    extraction=0.96, jepa_extraction=None):
    runs = {}
    for model in MODELS:
        runs[model] = {}
        for seed in SEEDS:
            if model == "rolejepa_final":
                arith, date = jepa_rates
                ext = extraction if jepa_extraction is None else \
                    jepa_extraction
            elif model == "rolece_final":
                arith, date = ce_rates
                ext = extraction
            elif model == "rolece_dense":
                arith, date = dense_rates
                ext = extraction
            else:
                arith, date = tokenlm_rates
                ext = extraction
            col = None if model == "tokenlm" else (
                collapse if (collapse is not None
                             and model == "rolejepa_final")
                else {"effective_rank": 10.0, "energy_fraction": 0.9,
                      "mean_cosine": 0.1})
            runs[model][seed] = {
                "params": EXPECTED_PARAMS[model],
                "trainable": EXPECTED_PARAMS[model],
                "seconds": 10.0,
                "collapse": col,
                "families": {
                    fam: {"exact_rate": val, "extraction_rate": ext,
                          "verifier_pass_rate": 1.0, "by_template": {}}
                    for fam, val in (("arith", arith), ("date", date))},
                "last_loss_parts": {}, "train_log": [],
            }
    return runs


def run_self_test() -> dict:
    """Synthetic gate/outcome self-test (no artifacts, no data load)."""
    cases = {}
    # PASS: both family gaps >= .10, all G0-G4 true.
    g, o, d = compute_gates({"models": summarize_runs(_synthetic_runs(
        (0.60, 0.60), (0.45, 0.45)))})
    assert g == {"G0": True, "G1": True, "G2": True, "G3": True, "G4": True}
    assert o == "PASS" and d["G2"]["round16_strict"] is True
    cases["pass"] = {"gates": g, "outcome": o}
    # PARTIAL: strict G2 passes, G3 fails (tokenlm too strong), G0/G1 true.
    g, o, d = compute_gates({"models": summarize_runs(_synthetic_runs(
        (0.60, 0.60), (0.45, 0.45), tokenlm_rates=(0.55, 0.55)))})
    assert g["G0"] and g["G1"] and g["G2"] and not g["G3"]
    assert o == "PARTIAL"
    cases["partial_g3"] = {"gates": g, "outcome": o}
    # PARTIAL: strict G2 passes, G4 fails (collapse effective_rank < 3.0).
    g, o, d = compute_gates({"models": summarize_runs(_synthetic_runs(
        (0.60, 0.60), (0.45, 0.45), collapse={
            "effective_rank": 2.0, "energy_fraction": 0.9,
            "mean_cosine": 0.1}))})
    assert g["G0"] and g["G1"] and g["G2"] and not g["G4"]
    assert o == "PARTIAL"
    cases["partial_g4"] = {"gates": g, "outcome": o}
    # NO-GO: combined-only win (arith gap .00, date gap .20) fails strict G2.
    g, o, d = compute_gates({"models": summarize_runs(_synthetic_runs(
        (0.65, 0.70), (0.65, 0.50)))})
    assert g["G2"] is False and d["G2"]["combined_rule"] is True
    assert d["G2"]["each_family_rule"] is False
    assert o == "NO-GO"
    cases["combined_only_no_go"] = {"gates": g, "outcome": o}
    # NO-GO: date passes, arith fails strict per-family rule.
    g, o, d = compute_gates({"models": summarize_runs(_synthetic_runs(
        (0.55, 0.70), (0.50, 0.50)))})
    assert g["G2"] is False and o == "NO-GO"
    cases["arith_fail_no_go"] = {"gates": g, "outcome": o}
    # NO-GO: ceiling rule triggered (rolece_final family mean >= .90) even
    # though the each-family gap rule itself is satisfied (gap .10 both).
    g, o, d = compute_gates({"models": summarize_runs(_synthetic_runs(
        (1.00, 1.00), (0.90, 0.90)))})
    assert d["G2"]["each_family_rule"] is True
    assert g["G2"] is False and d["G2"]["ceiling_triggered"] is True
    assert d["ceiling_rule"]["triggered"] is True and o == "NO-GO"
    cases["ceiling_no_go"] = {"gates": g, "outcome": o}
    return {"self_test": "ok", "cases": cases}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", default="")
    parser.add_argument("--out", default="")
    parser.add_argument("--manifest", default=str(r16eval.E12_MANIFEST_PATH))
    parser.add_argument("--data-dir", default=str(r1.DATA_DIR))
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        report = run_self_test()
        print(json.dumps(report, indent=2))
        return 0
    if not args.artifacts or not args.out:
        parser.error("--artifacts and --out are required unless --self-test")

    manifest, manifest_problems = verify_manifest(args.manifest)
    runs, run_problems = load_runs(args.artifacts)
    problems = list(manifest_problems) + list(run_problems)
    summary = {
        "round": ROUND,
        "prereg": "docs/JEPA_APPLIED_ROUND16_PREREG.md",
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
            provenance = r16eval.verify_e12_manifest(
                manifest, Path(args.data_dir),
                expected_manifest_sha=EXPECTED_MANIFEST_SHA,
                expected_canonical_sha=EXPECTED_EVAL_SHA)
            eval_by_family = provenance["examples"]
            recomputed = provenance["canonical_eval_sha256"]
            if recomputed != EXPECTED_EVAL_SHA:
                problems.append(
                    f"recomputed E12 eval sha {recomputed} != "
                    f"{EXPECTED_EVAL_SHA}")
            for key, want in EXPECTED_INPUT_SHAS.items():
                got = provenance["source_shas"].get(key)
                if got != want:
                    problems.append(
                        f"source input sha {key}={got} != {want}")
        except Exception as exc:  # noqa: BLE001
            problems.append(f"frozen E12 eval verification failed: {exc}")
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
        "round16_strict": details["G2"]["round16_strict"],
    }
    summary["round16_strict_g2"] = bool(gates["G2"])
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
