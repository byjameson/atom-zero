"""Aggregate Applied Round17 run JSONs, verify frozen E13 manifest, gates.

Round17 freezes the EMA solution-view JEPA protocol: 7 arms x 10 fresh seeds
(50-59) = 70 runs on fresh E13 (720 prompts: 360 arith + 360 date, split seed
20261236, zero overlap with source/aug/legacy/consumed E1-E12).

Primary arm ``ema_multi``: online context view = masked step inputs (CE path
unchanged); target trunk T_xi = EMA copy (decay 0.996, updated after every
optimizer.step, frozen/eval/no_grad, initialized as online deepcopy) of the
online trunk (encoder+cell+ln, 1,561,216 frozen params) run on the gold
solution view (same prompt + step_gold_ids, step-causal).  Predictor P_phi =
2-layer non-residual MLP 128->256 GELU->128 (65,920 params).  Loss =
CE_final + 2.0 * L_align + 0.1 * (SIGReg(h_V) + SIGReg(p_V)); trainable total
1,791,872; target trunk 1,561,216 excluded from the optimizer.

Gate rules (pre-registered in docs/JEPA_APPLIED_ROUND17_PREREG.md, n=10 paired
per-seed differences, two-sided 95% t CI with t_{0.975,9} = 2.262, hardcoded
as T_CRIT_975_DF9):
  G0  integrity/provenance: all 70 runs valid/complete, frozen E13 pins,
      per-arm param/optimizer/loss-part/metrics schema, no extra/missing runs.
  Tier 1:
    (a) arith ema_multi - ce_final paired mean > 0 AND CI lower > +0.02
    (b) arith ema_multi - ce_dense point > 0 AND CI lower > 0
    (c) date ema_multi - ce_final point >= 0 AND CI lower > -0.02;
        date ema_multi - ce_dense point >= 0
    (d) health: every run finite/complete, extraction >= .95 per family in
        every run; latent_health online (all arms) and target/predictor (EMA
        arms) effective_rank >= 3.0 and energy_fraction >= .05, no NaN or
        collapse.
    (e) target sanity: mean target z_0 ridge probe accuracy for arithmetic
        step-0 intermediate result >= 0.50 (informative); both target and
        online probe accuracies reported; if target probe is near chance
        (<= max(0.20, majority_baseline + 0.05)) the summary label is exactly
        "target view uninformative" and Tier 1 fails.
  Tier 2 (JEPA-specific): arith ema_multi - comparator paired mean CI lower
      > 0 for EACH of sigreg_only, margin_aux, ema_single, ema_multi_shuffled.
  Outcome: NO-GO if G0 false; PASS iff G0 + Tier 1 + Tier 2; TIER1_ONLY iff
      G0 + Tier 1 (Tier 2 false); TIER2_ONLY iff G0 + Tier 2 (Tier 1 false);
      otherwise NO-GO.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))

import jepa_applied_round1_skill_fallback as r1  # noqa: E802
import jepa_applied_round2_aggregate as r2agg  # noqa: E802
import jepa_applied_round17_eval as r17eval  # noqa: E802
import jepa_applied_round17_skill_fallback as r17  # noqa: E802

ROUND = 17
SEEDS = tuple(r17.ROUND17_SEEDS)
STEPS = r17.ROUND17_STEPS
ARMS = tuple(r17.ROUND17_ARMS)
PRIMARY_ARM = r17.ROUND17_PRIMARY_ARM
EMA_ARMS = tuple(r17.ROUND17_EMA_ARMS)
COMPARATORS = tuple(a for a in ARMS if a != PRIMARY_ARM)
TIER2_COMPARATORS = ("sigreg_only", "margin_aux", "ema_single",
                     "ema_multi_shuffled")
T_CRIT_975_DF9 = 2.262
N_SEEDS = len(SEEDS)
EXPECTED_EVAL_SHA = r17eval.EXPECTED_E13_CANONICAL_SHA
EXPECTED_MANIFEST_SHA = r17eval.EXPECTED_E13_MANIFEST_SHA
EXPECTED_MANIFEST_REL = r17eval.E13_MANIFEST_REL
EXPECTED_SPLIT_VERSION = r17eval.E13_SPLIT_VERSION
EXPECTED_SPLIT_SEED = r17eval.E13_SEED
EXPECTED_INPUT_SHAS = dict(r2agg.EXPECTED_INPUT_SHAS)
FAMILIES = r1.FAMILIES
EVAL_TOTAL = r2agg.EVAL_TOTAL  # 360 rows per family
EVAL_TEMPLATE_COUNTS = r2agg.EVAL_TEMPLATE_COUNTS
EXPECTED_TRAINABLE_PARAMS = dict(r17.ROUND17_ARM_TRAINABLE_PARAMS)
EXPECTED_FROZEN_TARGET_PARAMS = dict(r17.ROUND17_ARM_FROZEN_TARGET_PARAMS)
EXPECTED_TOTAL_STATE_PARAMS = {
    arm: EXPECTED_TRAINABLE_PARAMS[arm] + EXPECTED_FROZEN_TARGET_PARAMS[arm]
    for arm in ARMS}
EXPECTED_ARM_MODEL = dict(r17.ROUND17_ARM_MODEL)

EXPECTED_CONFIG = dict(r2agg.EXPECTED_CONFIG)
EXPECTED_CONFIG["steps"] = STEPS
EXPECTED_CONFIG["dim"] = 128
EXPECTED_CONFIG["jepa_target"] = r17.ROUND17_JEPA_TARGET
EXPECTED_CONFIG["jepa_weight"] = 2.0
EXPECTED_CONFIG["sigreg_weight"] = 0.1
EXPECTED_CONFIG["margin_aux_weight"] = 0.2
EXPECTED_CONFIG["margin_aux_target"] = 1.0
EXPECTED_CONFIG["target_ema_decay"] = 0.996
# ``ema_decay`` stays the frozen base key 0.99 (unused; no target_encoder
# attr). The R17 target trunk decay is ``target_ema_decay`` = 0.996.
assert EXPECTED_CONFIG["ema_decay"] == 0.99
EXPECTED_COUNTS = dict(r2agg.EXPECTED_COUNTS)

AUG_VERSION = r17.AUG_VERSION
EXPECTED_AUG_MANIFEST_SHA = r17.EXPECTED_AUG_MANIFEST_SHA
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

LOSS_PART_KEYS = {
    "ce_final": ("ce",),
    "ce_dense": ("ce",),
    "sigreg_only": ("ce", "sigreg"),
    "margin_aux": ("ce", "margin_aux"),
    "ema_single": ("ce", "align", "sigreg_h", "sigreg_p", "sigreg"),
    "ema_multi": ("ce", "align", "sigreg_h", "sigreg_p", "sigreg"),
    "ema_multi_shuffled": ("ce", "align", "sigreg_h", "sigreg_p", "sigreg"),
}
LATENT_SCALARS = ("effective_rank", "energy_fraction", "mean_cosine")
CALIBRATION_SCALARS = (
    "margin_mean", "margin_median", "margin_frac_lt_0p5", "gold_nll_mean",
    "top1_accuracy", "brier_token", "ece_sequence",
    "teacher_forced_sequence_accuracy", "sequence_confidence_mean",
)
PROBE_SCALARS = ("ridge_accuracy", "ridge_mae", "majority_baseline_accuracy")
PROBE_LABELS = ("informative", "weakly informative",
                "target view uninformative", "not_applicable")

_check_family_bucket = r2agg._check_family_bucket
frozen_baselines = r2agg.frozen_baselines


def _reject_constant(value):
    raise ValueError(f"non-finite JSON constant {value!r}")


def _finite_tree(obj) -> bool:
    if isinstance(obj, bool) or obj is None or isinstance(obj, str):
        return True
    if isinstance(obj, (int,)):
        return True
    if isinstance(obj, float):
        return math.isfinite(obj)
    if isinstance(obj, dict):
        return all(_finite_tree(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return all(_finite_tree(v) for v in obj)
    return False


def _is_hex64(value) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(c in "0123456789abcdef" for c in value))


def verify_manifest(path=None):
    """Fast structural verification of frozen E13 manifest pins."""
    path = Path(path) if path else r17eval.E13_MANIFEST_PATH
    problems = []
    if not path.exists():
        return None, [f"missing E13 eval manifest {path}"]
    try:
        raw = path.read_bytes()
        data = json.loads(raw.decode("utf-8"), parse_constant=_reject_constant)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError,
            ValueError) as exc:
        return None, [f"unreadable E13 eval manifest {path}: {exc}"]
    manifest_sha = r1.sha256_bytes(raw.replace(b"\r\n", b"\n"))
    if manifest_sha != EXPECTED_MANIFEST_SHA:
        problems.append(
            f"E13 manifest file sha {manifest_sha} != "
            f"{EXPECTED_MANIFEST_SHA}")
    if data.get("round") != ROUND:
        problems.append(f"E13 manifest round {data.get('round')} != {ROUND}")
    if data.get("name") != "jepa_applied_round17_eval":
        problems.append(f"E13 manifest name {data.get('name')!r} mismatch")
    if data.get("prereg") != "docs/JEPA_APPLIED_ROUND17_PREREG.md":
        problems.append("E13 manifest prereg path mismatch")
    if data.get("split_version") != EXPECTED_SPLIT_VERSION:
        problems.append(
            f"E13 manifest split_version {data.get('split_version')} != "
            f"{EXPECTED_SPLIT_VERSION}")
    if int(data.get("split_seed", -1)) != EXPECTED_SPLIT_SEED:
        problems.append(
            f"E13 manifest split_seed {data.get('split_seed')} != "
            f"{EXPECTED_SPLIT_SEED}")
    if data.get("eval_sha256") != EXPECTED_EVAL_SHA:
        problems.append(
            f"E13 manifest eval sha {data.get('eval_sha256')} != "
            f"{EXPECTED_EVAL_SHA}")
    if data.get("canonical_eval_sha256") != EXPECTED_EVAL_SHA:
        problems.append("E13 manifest canonical_eval_sha256 mismatch")
    input_shas = data.get("input_shas", {})
    if set(input_shas) != set(EXPECTED_INPUT_SHAS):
        problems.append(
            f"E13 manifest input_shas keys {sorted(input_shas)} != "
            f"{sorted(EXPECTED_INPUT_SHAS)}")
    for key, want in EXPECTED_INPUT_SHAS.items():
        if input_shas.get(key) != want:
            problems.append(
                f"E13 manifest input sha {key}={input_shas.get(key)} != {want}")
    counts = data.get("counts", {})
    for key, want in EXPECTED_COUNTS.items():
        if counts.get(key) != want:
            problems.append(
                f"E13 manifest count {key}={counts.get(key)} != {want}")
    if counts.get("total") != r17eval.E13_TOTAL:
        problems.append(
            f"E13 manifest total {counts.get('total')} != {r17eval.E13_TOTAL}")
    templates = data.get("templates", {})
    for family in FAMILIES:
        key = f"{family}_eval"
        want = dict(r17eval.E13_FAMILY_TEMPLATE_QUOTAS[family])
        if templates.get(key) != want:
            problems.append(
                f"E13 manifest templates {key}={templates.get(key)} != {want}")
    audit = data.get("split_audit", {})
    audit_keys = [
        "overlap_with_source_train_dev_eval",
        "overlap_with_round5_aug",
        "overlap_with_legacy_round5_eval",
        "internal_prompt_overlap",
        "internal_id_overlap",
    ]
    audit_keys += [f"overlap_with_product_e{i}_eval" for i in range(1, 13)]
    for key in audit_keys:
        if audit.get(key) != 0:
            problems.append(f"E13 manifest split audit {key} != 0")
    for i in range(1, 13):
        if audit.get(f"product_e{i}_eval_rows") != 720:
            problems.append(
                f"E13 manifest split audit product_e{i}_eval_rows != 720")
    det = audit.get("deterministic", {})
    if det.get("ok") is not True or det.get("checked") != r17eval.E13_TOTAL \
            or det.get("deterministic_handled") != 0 \
            or det.get("route_mismatches") != 0:
        problems.append(f"E13 manifest deterministic audit mismatch: {det}")
    prov = data.get("provenance", {})
    ref = prov.get("e12_prompt_hashes_reference", {})
    if ref.get("sha256") != r17eval.E12_PROMPT_HASHES_SHA or \
            ref.get("source_manifest_sha256") != \
            r17eval.E12_SOURCE_MANIFEST_SHA or \
            ref.get("e12_canonical_sha256") != r17eval.E12_CANONICAL_SHA:
        problems.append("E13 manifest provenance e12 reference mismatch")
    return data, problems


def _check_latent_bucket(bucket, name, path, problems, required: bool):
    if bucket is None:
        if required:
            problems.append(f"missing latent_metrics {name} in {path}")
        return
    if not isinstance(bucket, dict):
        problems.append(f"invalid latent_metrics {name} in {path}")
        return
    for key in ("samples", "dim", "finite") + LATENT_SCALARS:
        if key not in bucket:
            problems.append(f"latent_metrics {name} missing {key} in {path}")
            return
    if not isinstance(bucket["finite"], bool) or not bucket["finite"]:
        problems.append(f"latent_metrics {name} non-finite in {path}")
    for key in LATENT_SCALARS:
        try:
            val = float(bucket[key])
        except (TypeError, ValueError):
            problems.append(
                f"latent_metrics {name}.{key} non-numeric in {path}")
            return
        if not math.isfinite(val):
            problems.append(
                f"latent_metrics {name}.{key} non-finite in {path}")


def _check_calibration_entry(entry, family, path, expected_n_seq, problems):
    if not isinstance(entry, dict):
        problems.append(f"missing calibration {family} in {path}")
        return
    for key in ("n_tokens", "n_sequences", "ece_sequence_bins",
                "ece_binning") + CALIBRATION_SCALARS:
        if key not in entry:
            problems.append(
                f"calibration {family} missing {key} in {path}")
            return
    if entry.get("n_sequences") != expected_n_seq:
        problems.append(
            f"calibration {family} n_sequences {entry.get('n_sequences')} != "
            f"{expected_n_seq} in {path}")
    if not isinstance(entry.get("n_tokens"), int) or \
            int(entry["n_tokens"]) <= 0:
        problems.append(f"calibration {family} n_tokens invalid in {path}")
    for key in CALIBRATION_SCALARS:
        try:
            val = float(entry[key])
        except (TypeError, ValueError):
            problems.append(
                f"calibration {family}.{key} non-numeric in {path}")
            return
        if not math.isfinite(val):
            problems.append(
                f"calibration {family}.{key} non-finite in {path}")
    if float(entry["margin_mean"]) < 0.0 or \
            float(entry["margin_median"]) < 0.0:
        problems.append(f"calibration {family} negative margin in {path}")
    for key in ("margin_frac_lt_0p5", "top1_accuracy", "brier_token",
                "ece_sequence", "teacher_forced_sequence_accuracy",
                "sequence_confidence_mean"):
        if not 0.0 <= float(entry[key]) <= 1.0:
            problems.append(
                f"calibration {family}.{key}={entry[key]} out of [0,1] in "
                f"{path}")
    if float(entry["gold_nll_mean"]) < 0.0:
        problems.append(f"calibration {family} negative NLL in {path}")
    bins = entry.get("ece_sequence_bins")
    if not isinstance(bins, list) or len(bins) != r17.ECE_BINS:
        problems.append(
            f"calibration {family} ece bins count invalid in {path}")
        return
    total_n = 0
    rec_ece = 0.0
    try:
        for b in bins:
            cnt = int(b["count"])
            total_n += cnt
            rec_ece += (cnt / float(expected_n_seq)) * abs(
                float(b["accuracy"]) - float(b["mean_confidence"]))
            if not (math.isfinite(float(b["accuracy"]))
                    and math.isfinite(float(b["mean_confidence"]))):
                problems.append(
                    f"calibration {family} non-finite ece bin in {path}")
    except (KeyError, TypeError, ValueError):
        problems.append(f"calibration {family} malformed ece bins in {path}")
        return
    if total_n != expected_n_seq:
        problems.append(
            f"calibration {family} ece bin counts sum {total_n} != "
            f"{expected_n_seq} in {path}")
    if abs(rec_ece - float(entry["ece_sequence"])) > 1e-4:
        problems.append(
            f"calibration {family} ece bin recomputation mismatch in {path}")


def _check_probe_entry(entry, path, label, required: bool, problems):
    if entry is None:
        if required:
            problems.append(f"missing probe {label} in {path}")
        return
    if not isinstance(entry, dict):
        problems.append(f"invalid probe {label} in {path}")
        return
    for key in PROBE_SCALARS + ("n", "n_folds", "ridge_lambda",
                                "standardized", "target", "folds"):
        if key not in entry:
            problems.append(f"probe {label} missing {key} in {path}")
            return
    if entry.get("n") != 360 or entry.get("n_folds") != r17.PROBE_FOLDS:
        problems.append(f"probe {label} n/folds mismatch in {path}")
    if float(entry.get("ridge_lambda")) != float(r17.PROBE_RIDGE_LAMBDA):
        problems.append(f"probe {label} ridge_lambda mismatch in {path}")
    if entry.get("standardized") is not True or \
            entry.get("target") != "gold_arith_step0_intermediate_result":
        problems.append(f"probe {label} protocol mismatch in {path}")
    for key in PROBE_SCALARS:
        try:
            val = float(entry[key])
        except (TypeError, ValueError):
            problems.append(f"probe {label}.{key} non-numeric in {path}")
            return
        if not math.isfinite(val):
            problems.append(f"probe {label}.{key} non-finite in {path}")
    for key in ("ridge_accuracy", "majority_baseline_accuracy"):
        if not 0.0 <= float(entry[key]) <= 1.0:
            problems.append(f"probe {label}.{key} out of [0,1] in {path}")
    if float(entry["ridge_mae"]) < 0.0:
        problems.append(f"probe {label} negative MAE in {path}")


def _check_arm_metrics(data, arm, path, problems):
    # Latent metrics / collapse.
    collapse = data.get("collapse")
    if not isinstance(collapse, dict) or not all(
            key in collapse for key in
            ("effective_rank", "energy_fraction", "mean_cosine")):
        problems.append(f"missing collapse metrics in {path}")
    lm = data.get("latent_metrics")
    if not isinstance(lm, dict) or set(lm) != {"h_V", "z_V", "p_V"}:
        problems.append(f"missing/invalid latent_metrics in {path}")
    else:
        _check_latent_bucket(lm.get("h_V"), "h_V", path, problems, True)
        is_ema = arm in EMA_ARMS
        _check_latent_bucket(lm.get("z_V"), "z_V", path, problems, is_ema)
        _check_latent_bucket(lm.get("p_V"), "p_V", path, problems, is_ema)
        if not is_ema:
            if lm.get("z_V") is not None or lm.get("p_V") is not None:
                problems.append(
                    f"non-EMA {arm} must have null z_V/p_V in {path}")
        else:
            for key in ("z_V", "p_V"):
                b = lm.get(key)
                if isinstance(b, dict):
                    for scalar in LATENT_SCALARS:
                        if float(b[scalar]) < 0.0:
                            problems.append(
                                f"latent_metrics {key}.{scalar} negative in "
                                f"{path}")
    lh = data.get("latent_health")
    if not isinstance(lh, dict) or lh.get("collapse_ok") is not True or \
            lh.get("all_present_ok") is not True:
        problems.append(f"latent_health not ok in {path}")
    else:
        for key in ("h_V", "z_V", "p_V"):
            sub = lh.get(key)
            if sub is None:
                continue
            if not isinstance(sub, dict) or sub.get("ok") is not True:
                problems.append(f"latent_health {key} not ok in {path}")
    # Calibration.
    cal = data.get("calibration")
    if not isinstance(cal, dict) or set(cal) != {"arith", "date", "combined"}:
        problems.append(f"missing/invalid calibration in {path}")
    else:
        _check_calibration_entry(cal.get("arith"), "arith", path, 360,
                                 problems)
        _check_calibration_entry(cal.get("date"), "date", path, 360,
                                 problems)
        _check_calibration_entry(cal.get("combined"), "combined", path, 720,
                                 problems)
    # Probes.
    probes = data.get("probes")
    if not isinstance(probes, dict) or set(probes) != {"arith_step0"}:
        problems.append(f"missing/invalid probes in {path}")
    else:
        p = probes.get("arith_step0")
        if not isinstance(p, dict):
            problems.append(f"invalid probes.arith_step0 in {path}")
        else:
            if p.get("n") != 360:
                problems.append(f"probe n != 360 in {path}")
            _check_probe_entry(p.get("online_h0"), path, "online_h0", True,
                               problems)
            is_ema = arm in EMA_ARMS
            _check_probe_entry(p.get("target_z0"), path, "target_z0",
                               is_ema, problems)
            if not is_ema:
                if p.get("target_z0") is not None or p.get("target_view") \
                        is not None:
                    problems.append(
                        f"non-EMA {arm} must have null target probe in {path}")
                if p.get("target_probe_informative") is not None or \
                        p.get("target_probe_label") != "not_applicable":
                    problems.append(
                        f"non-EMA {arm} target probe label mismatch in {path}")
            else:
                tz = p.get("target_z0")
                if isinstance(tz, dict):
                    acc = float(tz.get("ridge_accuracy", -1.0))
                    maj = float(tz.get("majority_baseline_accuracy", 1.0))
                    near_thr = max(r17.PROBE_NEAR_CHANCE_FLOOR,
                                   maj + r17.PROBE_NEAR_CHANCE_MARGIN)
                    if acc >= r17.PROBE_INFORMATIVE_THRESHOLD:
                        expect_label = "informative"
                    elif acc <= near_thr:
                        expect_label = "target view uninformative"
                    else:
                        expect_label = "weakly informative"
                    if tz.get("label") != expect_label or \
                            p.get("target_probe_label") != expect_label:
                        problems.append(
                            f"target probe label mismatch in {path}: "
                            f"{p.get('target_probe_label')} != {expect_label}")
                    if bool(p.get("target_probe_informative")) != (
                            expect_label == "informative"):
                        problems.append(
                            f"target probe informative flag mismatch in {path}")
                want_view = {"ema_single": "masked_context",
                             "ema_multi": "gold_solution",
                             "ema_multi_shuffled": "gold_solution"}[arm]
                if p.get("target_view") != want_view:
                    problems.append(
                        f"target_view {p.get('target_view')} != {want_view} "
                        f"in {path}")
    # Arithmetic error decomposition.
    ed = data.get("arithmetic_error_decomposition")
    if not isinstance(ed, dict):
        problems.append(f"missing arithmetic_error_decomposition in {path}")
    else:
        counts = ed.get("counts")
        if not isinstance(counts, dict) or \
                set(counts) != set(r17.ARITH_ERROR_CATEGORIES):
            problems.append(
                f"arithmetic_error_decomposition counts keys mismatch in "
                f"{path}")
        else:
            try:
                total = sum(int(v) for v in counts.values())
            except (TypeError, ValueError):
                problems.append(
                    f"non-integer arithmetic error counts in {path}")
            else:
                if total != int(ed.get("total_errors", -1)):
                    problems.append(
                        f"arithmetic error counts sum {total} != "
                        f"total_errors in {path}")
                arith_exact = data.get("families", {}).get(
                    "arith", {}).get("exact", -1)
                if int(ed.get("total_errors", -1)) != EVAL_TOTAL - int(
                        arith_exact):
                    problems.append(
                        f"arithmetic total_errors mismatch with exact count "
                        f"in {path}")
                if int(ed.get("total_rows", -1)) != EVAL_TOTAL:
                    problems.append(
                        f"arithmetic decomposition total_rows mismatch in "
                        f"{path}")
                if any(int(v) < 0 for v in counts.values()):
                    problems.append(
                        f"negative arithmetic error count in {path}")
                try:
                    tpl_sum = sum(int(v) for v in ed.get(
                        "errors_by_template", {}).values())
                    if tpl_sum != total:
                        problems.append(
                            f"arithmetic errors_by_template sum mismatch in "
                            f"{path}")
                except (TypeError, ValueError):
                    problems.append(
                        f"invalid errors_by_template in {path}")


def _check_loss_parts(data, arm, path, problems):
    parts = data.get("last_loss_parts")
    if not isinstance(parts, dict):
        problems.append(f"missing last_loss_parts in {path}")
        return
    required = set(LOSS_PART_KEYS[arm])
    if not required.issubset(parts):
        problems.append(
            f"{arm} missing last_loss_parts keys "
            f"{sorted(required - set(parts))} in {path}")
    for key, value in parts.items():
        try:
            val = float(value)
        except (TypeError, ValueError):
            problems.append(
                f"non-numeric last_loss_parts {key} in {path}")
            continue
        if not math.isfinite(val) or val < 0.0:
            problems.append(f"invalid last_loss_parts {key}={val} in {path}")
    if arm in ("ce_final", "ce_dense"):
        allowed = {"ce"}
    elif arm == "sigreg_only":
        allowed = {"ce", "sigreg"}
    elif arm == "margin_aux":
        allowed = {"ce", "margin_aux"}
    else:
        allowed = {"ce", "align", "sigreg_h", "sigreg_p", "sigreg"}
    extra = set(parts) - allowed
    if extra:
        problems.append(
            f"{arm} unexpected last_loss_parts keys {sorted(extra)} in {path}")
    if arm in EMA_ARMS and all(k in parts for k in
                               ("sigreg_h", "sigreg_p", "sigreg")):
        if abs(float(parts["sigreg"]) - (
                float(parts["sigreg_h"]) + float(parts["sigreg_p"]))) > 1e-4:
            problems.append(f"sigreg part sum mismatch in {path}")


def _check_param_breakdown(data, arm, path, problems):
    pb = data.get("param_breakdown")
    if not isinstance(pb, dict) or not isinstance(pb.get("trainable"), dict) \
            or not isinstance(pb.get("frozen"), dict):
        problems.append(f"missing/invalid param_breakdown in {path}")
        return
    try:
        trainable_sum = sum(int(v) for v in pb["trainable"].values())
        frozen_sum = sum(int(v) for v in pb["frozen"].values())
    except (TypeError, ValueError):
        problems.append(f"non-integer param_breakdown in {path}")
        return
    if trainable_sum != EXPECTED_TRAINABLE_PARAMS[arm]:
        problems.append(
            f"param_breakdown trainable sum {trainable_sum} != "
            f"{EXPECTED_TRAINABLE_PARAMS[arm]} in {path}")
    if frozen_sum != EXPECTED_FROZEN_TARGET_PARAMS[arm]:
        problems.append(
            f"param_breakdown frozen sum {frozen_sum} != "
            f"{EXPECTED_FROZEN_TARGET_PARAMS[arm]} in {path}")
    jepa_keys = {str(k): int(v) for k, v in pb["trainable"].items()
                 if str(k).startswith("jepa_")}
    if arm in EMA_ARMS:
        if jepa_keys != {"jepa_predictor": 65920}:
            problems.append(
                f"EMA arm jepa trainable keys mismatch {jepa_keys} in {path}")
        if pb["frozen"] != {"target_trunk": 1561216}:
            problems.append(
                f"EMA arm frozen target trunk mismatch {pb['frozen']} in "
                f"{path}")
    else:
        if jepa_keys:
            problems.append(
                f"{arm} must have no jepa trainable params {jepa_keys} in "
                f"{path}")
        if pb["frozen"]:
            problems.append(
                f"{arm} must have empty frozen breakdown in {path}")
        if "jepa_predictor" in pb["trainable"]:
            problems.append(f"{arm} must not have jepa_predictor in {path}")


def _verify_run(data, arm, seed, path, problems):
    if data.get("diagnostic") is not False:
        problems.append(f"non-final/diagnostic run in {path}")
    if data.get("frozen_eval") is not True:
        problems.append(f"run not marked frozen_eval in {path}")
    if data.get("round") != ROUND:
        problems.append(f"round {data.get('round')} != {ROUND} in {path}")
    if data.get("scheme") != r17.ROUND17_SCHEME:
        problems.append(f"scheme mismatch in {path}")
    if data.get("arm") != arm:
        problems.append(f"arm {data.get('arm')} != {arm} in {path}")
    if data.get("seed") != seed:
        problems.append(f"seed {data.get('seed')} != {seed} in {path}")
    if data.get("model") != EXPECTED_ARM_MODEL[arm]:
        problems.append(
            f"model {data.get('model')} != {EXPECTED_ARM_MODEL[arm]} in "
            f"{path}")
    if data.get("eval_sha256") != EXPECTED_EVAL_SHA:
        problems.append(
            f"eval sha mismatch in {path}: {data.get('eval_sha256')}")
    if data.get("eval_canonical_sha256") != EXPECTED_EVAL_SHA:
        problems.append(f"eval canonical sha mismatch in {path}")
    for key, want in EXPECTED_CONFIG.items():
        if data.get(key) != want:
            problems.append(
                f"config {key}={data.get(key)} != {want} in {path}")
    if data.get("jepa_predictor_residual", False) is not False:
        problems.append(
            f"jepa_predictor_residual must be absent/false in {path}")
    if data.get("steps_configured") != STEPS or \
            data.get("steps_completed") != STEPS:
        problems.append(
            f"steps incomplete in {path}: configured="
            f"{data.get('steps_configured')} completed="
            f"{data.get('steps_completed')} expected={STEPS}")
    if data.get("eval_manifest") != EXPECTED_MANIFEST_REL:
        problems.append(
            f"eval manifest {data.get('eval_manifest')} != "
            f"{EXPECTED_MANIFEST_REL} in {path}")
    if data.get("eval_manifest_sha256") != EXPECTED_MANIFEST_SHA:
        problems.append(
            f"eval manifest sha {data.get('eval_manifest_sha256')} != "
            f"{EXPECTED_MANIFEST_SHA} in {path}")
    if data.get("split_version") != EXPECTED_SPLIT_VERSION:
        problems.append(f"split_version mismatch in {path}")
    if data.get("split_seed") != EXPECTED_SPLIT_SEED:
        problems.append(f"split_seed mismatch in {path}")
    input_shas = data.get("input_shas", {})
    for key, want in EXPECTED_INPUT_SHAS.items():
        if input_shas.get(key) != want:
            problems.append(
                f"input sha {key}={input_shas.get(key)} != {want} in {path}")
    if data.get("tokenizer_sha256") != EXPECTED_INPUT_SHAS["tokenizer"]:
        problems.append(f"tokenizer sha mismatch in {path}")
    if data.get("params") != EXPECTED_TRAINABLE_PARAMS[arm]:
        problems.append(
            f"params {data.get('params')} != "
            f"{EXPECTED_TRAINABLE_PARAMS[arm]} in {path}")
    if data.get("trainable") != EXPECTED_TRAINABLE_PARAMS[arm]:
        problems.append(
            f"trainable {data.get('trainable')} != "
            f"{EXPECTED_TRAINABLE_PARAMS[arm]} in {path}")
    if data.get("frozen_target_params") != EXPECTED_FROZEN_TARGET_PARAMS[arm]:
        problems.append(
            f"frozen_target_params {data.get('frozen_target_params')} != "
            f"{EXPECTED_FROZEN_TARGET_PARAMS[arm]} in {path}")
    if data.get("total_state_params") != EXPECTED_TOTAL_STATE_PARAMS[arm]:
        problems.append(
            f"total_state_params {data.get('total_state_params')} != "
            f"{EXPECTED_TOTAL_STATE_PARAMS[arm]} in {path}")
    _check_param_breakdown(data, arm, path, problems)
    _check_loss_parts(data, arm, path, problems)
    oa = data.get("optimizer_audit")
    if not isinstance(oa, dict):
        problems.append(f"missing optimizer_audit in {path}")
    else:
        expect_ema = STEPS if arm in EMA_ARMS else 0
        if oa.get("optimizer_numel") != EXPECTED_TRAINABLE_PARAMS[arm]:
            problems.append(f"optimizer_numel mismatch in {path}")
        if oa.get("target_tensors_in_optimizer") != 0:
            problems.append(
                f"target trunk in optimizer ({oa.get('target_tensors_in_optimizer')}) "
                f"in {path}")
        if oa.get("target_grad_none_after_train") is not True:
            problems.append(
                f"target_grad_none_after_train not true in {path}")
        if oa.get("ema_updates") != expect_ema or \
                oa.get("ema_expected_updates") != expect_ema:
            problems.append(
                f"EMA update count mismatch in {path}: "
                f"{oa.get('ema_updates')}/{oa.get('ema_expected_updates')} "
                f"!= {expect_ema}")
    aug = data.get("augmentation")
    if not isinstance(aug, dict):
        problems.append(f"missing augmentation provenance in {path}")
    else:
        if aug.get("version") != AUG_VERSION:
            problems.append(f"augmentation version mismatch in {path}")
        if aug.get("manifest_sha256") != EXPECTED_AUG_MANIFEST_SHA:
            problems.append(f"augmentation manifest sha mismatch in {path}")
        if aug.get("canonical_sha256") != EXPECTED_AUG_CANONICAL_SHA:
            problems.append(f"augmentation canonical sha mismatch in {path}")
        if aug.get("rows_sha256") != EXPECTED_AUG_ROWS_SHA:
            problems.append(f"augmentation rows sha mismatch in {path}")
        for key, want in EXPECTED_AUG_COUNTS.items():
            if aug.get(key) != want:
                problems.append(
                    f"augmentation {key}={aug.get(key)} != {want} in {path}")
        if aug.get("date_template_rows") != EXPECTED_AUG_DATE_TEMPLATE_ROWS:
            problems.append(f"augmentation date template rows mismatch in {path}")
    families = data.get("families")
    if not isinstance(families, dict):
        problems.append(f"missing families dict in {path}")
    else:
        for family in FAMILIES:
            problems.extend(_check_family_bucket(
                families.get(family), family, path))
            bucket = families.get(family)
            if isinstance(bucket, dict):
                # extraction >= .95 per family in every run is gate (d);
                # store raw count consistency and require per-row fields.
                rows = bucket.get("rows", [])
                for row in rows:
                    if not isinstance(row, dict) or not all(
                            k in row for k in
                            ("id", "template", "prompt", "expected", "output",
                             "final", "passed", "extracted")):
                        problems.append(
                            f"malformed row in {family} {path}")
                        break
    if not _is_hex64(str(data.get("saved_model_sha256", ""))):
        problems.append(f"missing/invalid saved_model_sha256 in {path}")
    _check_arm_metrics(data, arm, path, problems)
    if not _finite_tree(data):
        problems.append(f"non-finite value in run JSON {path}")


def load_runs(artifacts):
    """Load and fail-closed validate all 70 run JSONs (7 arms x 10 seeds)."""
    runs = {arm: {} for arm in ARMS}
    problems = []
    artifacts = Path(artifacts)
    expected_run_files = {
        f"run_{arm}_s{seed}.json" for arm in ARMS for seed in SEEDS}
    if artifacts.exists():
        actual_run_files = {
            p.name for p in artifacts.glob("run_*.json")}
        for extra in sorted(actual_run_files - expected_run_files):
            problems.append(f"unexpected extra run file in artifacts: {extra}")
    else:
        problems.append(f"missing artifacts directory {artifacts}")
    for arm in ARMS:
        for seed in SEEDS:
            path = artifacts / f"run_{arm}_s{seed}.json"
            if not path.exists():
                problems.append(f"missing {path}")
                continue
            try:
                raw = path.read_bytes().decode("utf-8")
                data = json.loads(raw, parse_constant=_reject_constant)
            except (OSError, UnicodeDecodeError, json.JSONDecodeError,
                    ValueError) as exc:
                problems.append(f"unreadable {path}: {exc}")
                continue
            if not isinstance(data, dict):
                problems.append(f"run JSON is not an object: {path}")
                continue
            _verify_run(data, arm, seed, path, problems)
            runs[arm][seed] = data
    return runs, problems


def verify_run_family_ids(runs, eval_by_family):
    """Fail-closed check that every run's eval rows match frozen E13 rows."""
    problems = []
    expected = {
        family: [ex["id"] for ex in eval_by_family[family]]
        for family in FAMILIES}
    for arm in ARMS:
        for seed in SEEDS:
            run = runs.get(arm, {}).get(seed, {})
            for family in FAMILIES:
                bucket = run.get("families", {}).get(family, {})
                rows = bucket.get("rows", [])
                ids = [row.get("id") for row in rows]
                if ids != expected[family]:
                    problems.append(
                        f"row ids/order mismatch vs E13 for {arm} seed {seed} "
                        f"{family}")
                    continue
                ex_by_id = {ex["id"]: ex for ex in eval_by_family[family]}
                for row in rows:
                    ex = ex_by_id[row["id"]]
                    if str(row.get("expected")) != str(ex["final"]) or \
                            row.get("template") != ex["template"]:
                        problems.append(
                            f"row expected/template mismatch vs E13 for "
                            f"{arm} seed {seed} {row.get('id')}")
                        break
                    passed = bool(row.get("passed"))
                    extracted = bool(row.get("extracted"))
                    if passed and not extracted:
                        problems.append(
                            f"passed row not extracted for {arm} seed {seed} "
                            f"{row.get('id')}")
                        break
    return problems


def _stat(values, digits: int = 6):
    rounded = [round(float(value), digits) for value in values]
    return {
        "mean": round(statistics.mean(rounded), digits),
        "seeds": rounded,
        "min": min(rounded),
        "max": max(rounded),
    }


def paired_diff_stats(primary_values, comparator_values,
                      t_crit: float = T_CRIT_975_DF9) -> dict:
    """Paired per-seed difference statistics and two-sided 95% t CI."""
    if len(primary_values) != len(comparator_values):
        raise ValueError("paired samples must have equal length")
    n = len(primary_values)
    if n < 2:
        raise ValueError("paired t CI needs n >= 2")
    diffs = [float(p) - float(c) for p, c in
             zip(primary_values, comparator_values)]
    mean = sum(diffs) / n
    sd = statistics.stdev(diffs)
    se = sd / math.sqrt(n)
    half = float(t_crit) * se
    return {
        "n": n,
        "t_crit": float(t_crit),
        "diffs": [round(d, 6) for d in diffs],
        "mean": round(mean, 6),
        "sd": round(sd, 6),
        "se": round(se, 6),
        "ci_lower": round(mean - half, 6),
        "ci_upper": round(mean + half, 6),
        "positive_count": int(sum(1 for d in diffs if d > 0.0)),
        "point_positive": bool(mean > 0.0),
        # gate booleans use unrounded mean/lower
        "_mean_raw": mean,
        "_ci_lower_raw": mean - half,
    }


def _probe_label_from_mean(acc: float, majority: float) -> tuple[bool, str, float]:
    near_thr = max(r17.PROBE_NEAR_CHANCE_FLOOR,
                   float(majority) + r17.PROBE_NEAR_CHANCE_MARGIN)
    informative = bool(float(acc) >= r17.PROBE_INFORMATIVE_THRESHOLD)
    if informative:
        label = "informative"
    elif float(acc) <= near_thr:
        label = "target view uninformative"
    else:
        label = "weakly informative"
    return informative, label, round(near_thr, 6)


def summarize_runs(runs):
    """Summarize all arms, paired comparisons, contingency and gate inputs."""
    models = {}
    for arm in ARMS:
        families = {}
        for family in FAMILIES:
            exact = [runs[arm][seed]["families"][family]["exact_rate"]
                     for seed in SEEDS]
            extracted = [
                runs[arm][seed]["families"][family]["extraction_rate"]
                for seed in SEEDS]
            verifier = [
                runs[arm][seed]["families"][family].get(
                    "verifier_pass_rate", 0.0)
                for seed in SEEDS]
            templates = sorted({
                tpl for seed in SEEDS
                for tpl in runs[arm][seed]["families"][family]
                .get("by_template", {})})
            by_template = {}
            for tpl in templates:
                tpl_exact = [
                    runs[arm][seed]["families"][family]["by_template"]
                    .get(tpl, {}).get("exact_rate", 0.0) for seed in SEEDS]
                tpl_ext = [
                    runs[arm][seed]["families"][family]["by_template"]
                    .get(tpl, {}).get("extraction_rate", 0.0)
                    for seed in SEEDS]
                by_template[tpl] = {
                    "exact": _stat(tpl_exact),
                    "extraction_rate": _stat(tpl_ext),
                }
            families[family] = {
                "exact": _stat(exact),
                "extraction_rate": _stat(extracted),
                "verifier_pass_rate": _stat(verifier),
                "per_seed": {
                    str(seed): {
                        "exact_rate": runs[arm][seed]["families"][family][
                            "exact_rate"],
                        "extraction_rate": runs[arm][seed]["families"][
                            family]["extraction_rate"],
                        "verifier_pass_rate": runs[arm][seed]["families"][
                            family].get("verifier_pass_rate", 0.0),
                    } for seed in SEEDS},
                "by_template": by_template,
            }
        combined_exact = [
            statistics.mean(
                runs[arm][seed]["families"][f]["exact_rate"]
                for f in FAMILIES) for seed in SEEDS]
        combined_extract = [
            statistics.mean(
                runs[arm][seed]["families"][f]["extraction_rate"]
                for f in FAMILIES) for seed in SEEDS]
        combined_verifier = [
            statistics.mean(
                runs[arm][seed]["families"][f].get(
                    "verifier_pass_rate", 0.0)
                for f in FAMILIES) for seed in SEEDS]
        collapses = [runs[arm][seed].get("collapse") for seed in SEEDS]
        collapse_mean = None
        if all(isinstance(c, dict) for c in collapses):
            collapse_mean = {
                key: round(statistics.mean(
                    [float(c[key]) for c in collapses]), 6)
                for key in ("effective_rank", "energy_fraction",
                            "mean_cosine")}
        # Latent metric means / health.
        latent_mean = {}
        for key in ("h_V", "z_V", "p_V"):
            vals = [runs[arm][seed].get("latent_metrics", {}).get(key)
                    for seed in SEEDS]
            if all(isinstance(v, dict) for v in vals):
                latent_mean[key] = {
                    scalar: round(statistics.mean(
                        [float(v[scalar]) for v in vals]), 6)
                    for scalar in LATENT_SCALARS}
                latent_mean[key]["samples"] = int(vals[0].get("samples", 0))
                latent_mean[key]["dim"] = int(vals[0].get("dim", 0))
            else:
                latent_mean[key] = None
        latent_ok = True
        for seed in SEEDS:
            lh = runs[arm][seed].get("latent_health", {})
            lm = runs[arm][seed].get("latent_metrics", {})
            if lh.get("collapse_ok") is not True or \
                    lh.get("all_present_ok") is not True:
                latent_ok = False
            h = lm.get("h_V")
            if not isinstance(h, dict) or not h.get("finite", False) or \
                    float(h.get("effective_rank", 0.0)) < 3.0 or \
                    float(h.get("energy_fraction", 0.0)) < 0.05:
                latent_ok = False
            if arm in EMA_ARMS:
                for key in ("z_V", "p_V"):
                    b = lm.get(key)
                    if not isinstance(b, dict) or not b.get("finite", False) \
                            or float(b.get("effective_rank", 0.0)) < 3.0 \
                            or float(b.get("energy_fraction", 0.0)) < 0.05:
                        latent_ok = False
            else:
                if lm.get("z_V") is not None or lm.get("p_V") is not None:
                    latent_ok = False
        # Extraction threshold per run/family (gate d).
        ext_ok = {
            family: all(float(v) >= 0.95 for v in families[family][
                "extraction_rate"]["seeds"])
            for family in FAMILIES}
        # Calibration means.
        calibration_mean = {}
        for fam_key in ("arith", "date", "combined"):
            cal_vals = [
                runs[arm][seed].get("calibration", {}).get(fam_key, {})
                for seed in SEEDS]
            entry = {}
            for scalar in CALIBRATION_SCALARS:
                entry[scalar] = _stat([
                    float(c.get(scalar, 0.0)) for c in cal_vals])
            entry["n_tokens"] = [int(c.get("n_tokens", 0))
                                 for c in cal_vals]
            entry["n_sequences"] = [int(c.get("n_sequences", 0))
                                    for c in cal_vals]
            calibration_mean[fam_key] = entry
        # Probes means.
        probe_vals = [runs[arm][seed].get("probes", {}).get(
            "arith_step0", {}) for seed in SEEDS]
        online_vals = [p.get("online_h0") for p in probe_vals]
        target_vals = [p.get("target_z0") for p in probe_vals]
        online_summary = None
        if all(isinstance(v, dict) for v in online_vals):
            online_summary = {
                key: _stat([float(v[key]) for v in online_vals])
                for key in PROBE_SCALARS}
            online_summary["n"] = 360
        target_summary = None
        target_labels = [p.get("target_probe_label") for p in probe_vals]
        target_informative = [bool(p.get("target_probe_informative"))
                              for p in probe_vals
                              if p.get("target_probe_informative") is not None]
        if arm in EMA_ARMS and all(isinstance(v, dict) for v in target_vals):
            target_summary = {
                key: _stat([float(v[key]) for v in target_vals])
                for key in PROBE_SCALARS}
            target_summary["n"] = 360
            target_summary["labels_per_seed"] = target_labels
            acc_mean = float(target_summary["ridge_accuracy"]["mean"])
            maj_mean = float(
                target_summary["majority_baseline_accuracy"]["mean"])
            inf_mean, label_mean, thr = _probe_label_from_mean(
                acc_mean, maj_mean)
            target_summary["mean_probe_informative"] = bool(inf_mean)
            target_summary["mean_probe_label"] = label_mean
            target_summary["mean_near_chance_threshold"] = thr
            target_summary["informative_seeds"] = int(sum(target_informative))
            target_summary["uninformative_seeds"] = int(sum(
                1 for lbl in target_labels
                if lbl == "target view uninformative"))
        probes_summary = {
            "online_h0": online_summary,
            "target_z0": target_summary,
            "target_probe_labels_per_seed": target_labels,
        }
        # Arithmetic error decomposition pooled across seeds.
        error_counts = {key: 0 for key in r17.ARITH_ERROR_CATEGORIES}
        errors_by_template = {}
        total_errors = 0
        total_rows = 0
        for seed in SEEDS:
            ed = runs[arm][seed].get("arithmetic_error_decomposition", {})
            for key, val in ed.get("counts", {}).items():
                if key in error_counts:
                    error_counts[key] += int(val)
            for tpl, val in ed.get("errors_by_template", {}).items():
                errors_by_template[tpl] = (
                    errors_by_template.get(tpl, 0) + int(val))
            total_errors += int(ed.get("total_errors", 0))
            total_rows += int(ed.get("total_rows", 0))
        error_summary = {
            "total_rows": total_rows,
            "total_errors": total_errors,
            "error_rate": round(total_errors / total_rows, 6)
            if total_rows else 0.0,
            "counts": error_counts,
            "fractions_of_errors": {
                key: (round(value / total_errors, 6)
                      if total_errors else 0.0)
                for key, value in error_counts.items()},
            "errors_by_template": dict(sorted(errors_by_template.items())),
            "per_seed": {
                str(seed): {
                    "counts": runs[arm][seed].get(
                        "arithmetic_error_decomposition", {}).get(
                            "counts", {}),
                    "total_errors": runs[arm][seed].get(
                        "arithmetic_error_decomposition", {}).get(
                            "total_errors", 0),
                } for seed in SEEDS},
        }
        # Loss parts means per key.
        loss_keys = set()
        for seed in SEEDS:
            parts = runs[arm][seed].get("last_loss_parts", {})
            if isinstance(parts, dict):
                loss_keys.update(parts)
        loss_mean = {}
        for key in sorted(loss_keys):
            vals = [runs[arm][seed].get("last_loss_parts", {}).get(key)
                    for seed in SEEDS]
            if all(v is not None for v in vals):
                loss_mean[key] = _stat([float(v) for v in vals])
        seconds = [float(runs[arm][seed].get("seconds", 0.0))
                   for seed in SEEDS]
        complete_finite = all(
            runs[arm][seed].get("steps_configured") == STEPS and
            runs[arm][seed].get("steps_completed") == STEPS and
            _finite_tree(runs[arm][seed])
            for seed in SEEDS)
        models[arm] = {
            "params": [runs[arm][seed].get("params") for seed in SEEDS],
            "trainable": [runs[arm][seed].get("trainable")
                          for seed in SEEDS],
            "frozen_target_params": [
                runs[arm][seed].get("frozen_target_params")
                for seed in SEEDS],
            "total_state_params": [
                runs[arm][seed].get("total_state_params")
                for seed in SEEDS],
            "seconds": [round(v, 1) for v in seconds],
            "seconds_mean": round(statistics.mean(seconds), 1),
            "families": families,
            "combined": {
                "exact": _stat(combined_exact),
                "extraction_rate": _stat(combined_extract),
                "verifier_pass_rate": _stat(combined_verifier),
            },
            "collapse_mean": collapse_mean,
            "collapse_seeds": collapses,
            "latent_metrics_mean": latent_mean,
            "latent_health": {
                "all_seeds_ok": bool(latent_ok),
                "collapse_ok_seeds": [
                    bool(runs[arm][seed].get("latent_health", {}).get(
                        "collapse_ok", False)) for seed in SEEDS],
            },
            "health": {
                "complete_finite": bool(complete_finite),
                "extraction_all_ge_095": ext_ok,
                "min_extraction": {
                    fam: min(families[fam]["extraction_rate"]["seeds"])
                    for fam in FAMILIES},
            },
            "calibration_mean": calibration_mean,
            "probes": probes_summary,
            "arithmetic_error_decomposition": error_summary,
            "last_loss_parts": [
                runs[arm][seed].get("last_loss_parts") for seed in SEEDS],
            "last_loss_parts_mean": loss_mean,
            "train_log": [runs[arm][seed].get("train_log")
                          for seed in SEEDS],
        }

    # Paired per-seed comparisons (raw values before rounding).
    paired = {}
    for comp in COMPARATORS:
        key = f"{PRIMARY_ARM}_vs_{comp}"
        paired[key] = {}
        for family in FAMILIES:
            p_vals = [runs[PRIMARY_ARM][seed]["families"][family][
                "exact_rate"] for seed in SEEDS]
            c_vals = [runs[comp][seed]["families"][family]["exact_rate"]
                      for seed in SEEDS]
            paired[key][family] = paired_diff_stats(p_vals, c_vals)

    # Matched-pair contingency pooled across seeds (when rows are present).
    contingency = {}
    for comp in COMPARATORS:
        key = f"{PRIMARY_ARM}_vs_{comp}"
        contingency[key] = {}
        for family in FAMILIES:
            pooled = {"both_correct": 0, "primary_only_correct": 0,
                      "comparator_only_correct": 0, "both_wrong": 0,
                      "total": 0}
            per_seed = {}
            ok = True
            for seed in SEEDS:
                p_rows = runs[PRIMARY_ARM][seed]["families"][family].get(
                    "rows", [])
                c_rows = runs[comp][seed]["families"][family].get(
                    "rows", [])
                if not p_rows or not c_rows:
                    ok = False
                    break
                p_map = {row["id"]: bool(row["passed"]) for row in p_rows}
                c_map = {row["id"]: bool(row["passed"]) for row in c_rows}
                if set(p_map) != set(c_map):
                    raise ValueError(
                        f"matched-pair id mismatch {key} seed {seed} "
                        f"{family}")
                counts = {"both_correct": 0, "primary_only_correct": 0,
                          "comparator_only_correct": 0, "both_wrong": 0,
                          "total": len(p_map)}
                for rid, p_pass in p_map.items():
                    c_pass = c_map[rid]
                    if p_pass and c_pass:
                        counts["both_correct"] += 1
                    elif p_pass and not c_pass:
                        counts["primary_only_correct"] += 1
                    elif not p_pass and c_pass:
                        counts["comparator_only_correct"] += 1
                    else:
                        counts["both_wrong"] += 1
                for k in pooled:
                    pooled[k] += counts[k]
                per_seed[str(seed)] = counts
            if not ok:
                contingency[key][family] = None
                continue
            total = pooled["total"]
            rates = {
                k: (round(pooled[k] / total, 6) if total else 0.0)
                for k in ("both_correct", "primary_only_correct",
                          "comparator_only_correct", "both_wrong")}
            contingency[key][family] = {
                "counts": pooled, "rates": rates, "per_seed": per_seed,
                "n_seeds": N_SEEDS, "n_per_seed": EVAL_TOTAL}
    return {
        "models": models,
        "paired_comparisons": paired,
        "matched_pair_contingency": contingency,
        "paired_t_crit": T_CRIT_975_DF9,
        "n_seeds": N_SEEDS,
    }


def compute_gates(summary):
    """Frozen R17 G0 + Tier 1 (a-e) + Tier 2 gates and outcome mapping."""
    models = summary["models"]
    paired = summary.get("paired_comparisons", {})
    g0 = bool(summary.get("integrity_ok", False)) and bool(
        summary.get("manifest_ok", True))

    def _stats(key, family):
        st = paired[f"{PRIMARY_ARM}_vs_{key}"][family]
        mean = float(st.get("_mean_raw", st["mean"]))
        lower = float(st.get("_ci_lower_raw", st["ci_lower"]))
        return st, mean, lower

    st_a, mean_a, lower_a = _stats("ce_final", "arith")
    t1a = bool(mean_a > 0.0 and lower_a > 0.02)
    st_b, mean_b, lower_b = _stats("ce_dense", "arith")
    t1b = bool(mean_b > 0.0 and lower_b > 0.0)
    st_c_ce, mean_c_ce, lower_c_ce = _stats("ce_final", "date")
    st_c_dense, mean_c_dense, lower_c_dense = _stats("ce_dense", "date")
    t1c_ce = bool(mean_c_ce >= 0.0 and lower_c_ce > -0.02)
    t1c_dense = bool(mean_c_dense >= 0.0)
    t1c = bool(t1c_ce and t1c_dense)

    # Health (d): all runs complete/finite, extraction >= .95 per family,
    # latent effective_rank/energy thresholds, no collapse/NaN.
    health_detail = {}
    all_complete_finite = True
    all_extraction_ok = True
    all_latent_ok = True
    extraction_mins = {family: 1.0 for family in FAMILIES}
    for arm in ARMS:
        row = models.get(arm, {})
        health = row.get("health", {})
        if not health.get("complete_finite", False):
            all_complete_finite = False
        if not isinstance(health.get("extraction_all_ge_095"), dict) or \
                not all(health["extraction_all_ge_095"].get(f, False)
                        for f in FAMILIES):
            all_extraction_ok = False
        for family in FAMILIES:
            try:
                vals = row["families"][family]["extraction_rate"]["seeds"]
                extraction_mins[family] = min(
                    extraction_mins[family], min(float(v) for v in vals))
                if any(float(v) < 0.95 for v in vals):
                    all_extraction_ok = False
            except (KeyError, TypeError, ValueError):
                all_extraction_ok = False
        lh = row.get("latent_health", {})
        if lh.get("all_seeds_ok") is not True:
            all_latent_ok = False
        health_detail[arm] = {
            "complete_finite": bool(health.get("complete_finite", False)),
            "extraction_all_ge_095": health.get(
                "extraction_all_ge_095"),
            "latent_all_seeds_ok": bool(lh.get("all_seeds_ok", False)),
        }
    t1d = bool(all_complete_finite and all_extraction_ok
               and all_latent_ok)

    # Target sanity (e): primary ema_multi target z_0 probe informative.
    primary_probes = models.get(PRIMARY_ARM, {}).get("probes", {})
    target_probe = primary_probes.get("target_z0")
    online_probe = primary_probes.get("online_h0")
    t1e = False
    target_acc = None
    target_majority = None
    target_label = "not_applicable"
    if isinstance(target_probe, dict):
        target_acc = float(target_probe["ridge_accuracy"]["mean"])
        target_majority = float(
            target_probe["majority_baseline_accuracy"]["mean"])
        inf_mean, target_label, near_thr = _probe_label_from_mean(
            target_acc, target_majority)
        t1e = bool(inf_mean and target_label == "informative")
    else:
        near_thr = None
    tier1_sub = {"a_arith_vs_ce_final": t1a, "b_arith_vs_ce_dense": t1b,
                 "c_date_non_inferiority": t1c, "d_health": t1d,
                 "e_target_sanity": t1e}
    t1a = bool(t1a)
    tier1 = bool(all(tier1_sub.values()))

    # Tier 2: primary vs each JEPA-specific comparator on arithmetic.
    tier2_sub = {}
    tier2_detail = {}
    for comp in TIER2_COMPARATORS:
        st, mean, lower = _stats(comp, "arith")
        ok = bool(mean > 0.0 and lower > 0.0)
        tier2_sub[comp] = ok
        tier2_detail[comp] = {
            "mean": st["mean"], "ci_lower": st["ci_lower"],
            "ci_upper": st["ci_upper"], "diffs": st["diffs"],
            "rule": "paired mean > 0 and 95% CI lower > 0",
        }
    tier2 = bool(all(tier2_sub.values()))

    if not g0:
        outcome = "NO-GO"
    elif tier1 and tier2:
        outcome = "PASS"
    elif tier1:
        outcome = "TIER1_ONLY"
    elif tier2:
        outcome = "TIER2_ONLY"
    else:
        outcome = "NO-GO"

    gates = {
        "G0": bool(g0),
        "T1a": bool(t1a),
        "T1b": bool(t1b),
        "T1c": bool(t1c),
        "T1d": bool(t1d),
        "T1e": bool(t1e),
        "Tier1": bool(tier1),
        "Tier2": bool(tier2),
    }
    details = {
        "G0": {"integrity_ok": bool(g0),
               "manifest_ok": bool(summary.get("manifest_ok", True))},
        "T1a": {
            "comparison": "ema_multi - ce_final (arith)",
            "mean": st_a["mean"], "ci_lower": st_a["ci_lower"],
            "ci_upper": st_a["ci_upper"], "diffs": st_a["diffs"],
            "rule": "mean > 0 AND 95% CI lower > +0.02",
            "pass": bool(t1a)},
        "T1b": {
            "comparison": "ema_multi - ce_dense (arith)",
            "mean": st_b["mean"], "ci_lower": st_b["ci_lower"],
            "ci_upper": st_b["ci_upper"], "diffs": st_b["diffs"],
            "rule": "mean > 0 AND 95% CI lower > 0",
            "pass": bool(t1b)},
        "T1c": {
            "ce_final": {
                "comparison": "ema_multi - ce_final (date)",
                "mean": st_c_ce["mean"], "ci_lower": st_c_ce["ci_lower"],
                "ci_upper": st_c_ce["ci_upper"], "diffs": st_c_ce["diffs"],
                "rule": "mean >= 0 AND 95% CI lower > -0.02",
                "pass": bool(t1c_ce)},
            "ce_dense": {
                "comparison": "ema_multi - ce_dense (date)",
                "mean": st_c_dense["mean"],
                "ci_lower": st_c_dense["ci_lower"],
                "ci_upper": st_c_dense["ci_upper"],
                "diffs": st_c_dense["diffs"],
                "rule": "mean >= 0",
                "pass": bool(t1c_dense)},
            "pass": bool(t1c)},
        "T1d": {
            "all_complete_finite": bool(all_complete_finite),
            "all_extraction_ge_095": bool(all_extraction_ok),
            "all_latent_ok": bool(all_latent_ok),
            "extraction_min": {f: round(float(v), 6)
                               for f, v in extraction_mins.items()},
            "per_arm": health_detail,
            "rule": (
                "all runs finite/complete; extraction >= .95 per family; "
                "online (all arms) and target/predictor (EMA arms) "
                "effective_rank >= 3.0 and energy_fraction >= .05; no NaN "
                "or collapse"),
            "pass": bool(t1d)},
        "T1e": {
            "target_probe_mean_accuracy": target_acc,
            "target_probe_majority_baseline": target_majority,
            "target_probe_label": target_label,
            "near_chance_threshold": near_thr,
            "informative_threshold": r17.PROBE_INFORMATIVE_THRESHOLD,
            "online_probe_mean_accuracy": (
                float(online_probe["ridge_accuracy"]["mean"])
                if isinstance(online_probe, dict) else None),
            "target_probe_labels_per_seed": primary_probes.get(
                "target_probe_labels_per_seed"),
            "rule": (
                "mean target z_0 ridge probe accuracy >= 0.50 = informative; "
                "near chance (<= max(0.20, majority + 0.05)) labelled "
                "'target view uninformative'"),
            "pass": bool(t1e)},
        "Tier2": {"comparators": tier2_detail, "subset": tier2_sub,
                  "rule": ("arith ema_multi vs each comparator: paired mean "
                           "> 0 AND 95% CI lower > 0")},
        "t_crit": T_CRIT_975_DF9,
        "n_seeds": N_SEEDS,
    }
    return gates, outcome, details


def _synthetic_run(arm, arith_rate, date_rate, ext=0.97,
                   target_acc=None, latent_ok=True, rows=True):
    """Build a minimal schema-complete synthetic run for self-tests."""
    families = {}
    for family, rate in (("arith", arith_rate), ("date", date_rate)):
        n_correct = int(round(360 * rate))
        family_rows = []
        if rows:
            family_rows = [
                {"id": f"{family}-{i}", "template": "",
                 "prompt": "", "expected": "", "output": "",
                 "final": "", "passed": i < n_correct,
                 "extracted": True}
                for i in range(360)]
        families[family] = {
            "exact": n_correct, "total": 360, "extracted": 360,
            "verifier_pass": 360, "by_template": {}, "rows": family_rows,
            "exact_rate": round(n_correct / 360, 4),
            "extraction_rate": round(ext, 4),
            "verifier_pass_rate": round(ext, 4),
        }
    fold = 1 if latent_ok else 2.0
    lm = {
        "h_V": {"samples": 100, "dim": 128, "effective_rank": 10.0 * fold,
                "energy_fraction": 0.5, "mean_cosine": 0.1, "finite": True},
        "z_V": ({"samples": 100, "dim": 128, "effective_rank": 10.0 * fold,
                 "energy_fraction": 0.5, "mean_cosine": 0.1, "finite": True}
                if arm in EMA_ARMS else None),
        "p_V": ({"samples": 100, "dim": 128, "effective_rank": 10.0 * fold,
                 "energy_fraction": 0.5, "mean_cosine": 0.1, "finite": True}
                if arm in EMA_ARMS else None),
    }
    lh = {
        "h_V": {"ok": latent_ok}, "z_V": (
            {"ok": latent_ok} if arm in EMA_ARMS else None),
        "p_V": ({"ok": latent_ok} if arm in EMA_ARMS else None),
        "all_present_ok": latent_ok, "collapse_ok": latent_ok,
    }
    cal_entry = {
        "n_tokens": 1000, "n_sequences": 360, "margin_mean": 1.0,
        "margin_median": 1.0, "margin_frac_lt_0p5": 0.1,
        "gold_nll_mean": 0.2, "top1_accuracy": 0.9, "brier_token": 0.05,
        "ece_sequence": 0.02, "ece_sequence_bins": [
            {"bin": i, "count": 36, "mean_confidence": 0.9,
             "accuracy": 0.9, "abs_gap": 0.0} for i in range(10)],
        "ece_binning": "equal_mass_sorted_confidence_id",
        "teacher_forced_sequence_accuracy": 0.9,
        "sequence_confidence_mean": 0.9,
    }
    probe_base = {
        "n": 360, "n_folds": 5, "ridge_lambda": 1.0, "standardized": True,
        "target": "gold_arith_step0_intermediate_result",
        "folds": "sha256(id) % n_folds", "ridge_accuracy": 0.5,
        "ridge_mae": 1.0, "majority_baseline_accuracy": 0.05,
    }
    target_z = None
    label = "not_applicable"
    if arm in EMA_ARMS:
        acc = 0.85 if target_acc is None else float(target_acc)
        target_z = dict(probe_base)
        target_z["ridge_accuracy"] = acc
        if acc >= r17.PROBE_INFORMATIVE_THRESHOLD:
            label = "informative"
        elif acc <= max(r17.PROBE_NEAR_CHANCE_FLOOR, 0.05 + 0.05):
            label = "target view uninformative"
        else:
            label = "weakly informative"
        target_z["label"] = label
        target_z["informative"] = label == "informative"
        target_z["near_chance_threshold"] = 0.20
        target_z["informative_threshold"] = 0.50
    return {
        "round": 17, "arm": arm, "seed": SEEDS[0], "seconds": 10.0,
        "params": EXPECTED_TRAINABLE_PARAMS[arm],
        "trainable": EXPECTED_TRAINABLE_PARAMS[arm],
        "frozen_target_params": EXPECTED_FROZEN_TARGET_PARAMS[arm],
        "total_state_params": EXPECTED_TOTAL_STATE_PARAMS[arm],
        "steps_configured": STEPS, "steps_completed": STEPS,
        "saved_model_sha256": "0" * 64,
        "families": families, "collapse": {
            "samples": 100, "dim": 128, "effective_rank": 10.0 * fold,
            "energy_fraction": 0.5, "mean_cosine": 0.1},
        "latent_metrics": lm, "latent_health": lh,
        "calibration": {"arith": dict(cal_entry),
                        "date": dict(cal_entry),
                        "combined": dict(cal_entry, n_sequences=720)},
        "probes": {"arith_step0": {
            "n": 360, "online_h0": dict(probe_base), "target_z0": target_z,
            "target_probe_informative": (
                (label == "informative") if target_z is not None else None),
            "target_probe_label": label,
            "target_view": {"ema_single": "masked_context",
                            "ema_multi": "gold_solution",
                            "ema_multi_shuffled": "gold_solution"}.get(arm),
        }},
        "arithmetic_error_decomposition": {
            "total_rows": 360, "total_correct": families["arith"]["exact"],
            "total_errors": 360 - families["arith"]["exact"],
            "counts": {k: (360 - families["arith"]["exact"] if k ==
                           "other_integer" else 0)
                       for k in r17.ARITH_ERROR_CATEGORIES},
            "errors_by_template": {},
        },
        "last_loss_parts": {}, "train_log": [],
    }


def _synthetic_runs(primary_arith, primary_date, ce_arith, ce_date,
                    dense_arith=None, dense_date=None,
                    comparators_arith=0.5, comparators_date=0.5,
                    ext=0.97, target_acc=0.85, latent_ok=True):
    if dense_arith is None:
        dense_arith = ce_arith
    if dense_date is None:
        dense_date = ce_date
    runs = {arm: {} for arm in ARMS}
    for seed in SEEDS:
        for arm in ARMS:
            if arm == "ema_multi":
                a, d = primary_arith, primary_date
            elif arm == "ce_final":
                a, d = ce_arith, ce_date
            elif arm == "ce_dense":
                a, d = dense_arith, dense_date
            else:
                a, d = comparators_arith, comparators_date
            run = _synthetic_run(
                arm, a, d, ext=ext,
                target_acc=(target_acc if arm in EMA_ARMS else None),
                latent_ok=latent_ok, rows=True)
            run["seed"] = seed
            runs[arm][seed] = run
    return runs


def run_self_test() -> dict:
    """Synthetic gate/outcome self-test (no artifacts, no data load)."""
    cases = {}

    def _run(name, primary_arith=0.60, primary_date=0.60,
             ce_arith=0.45, ce_date=0.55, dense_arith=0.45,
             dense_date=0.55, comp_arith=0.45, comp_date=0.55,
             ext=0.97, target_acc=0.85, latent_ok=True, integrity=True):
        runs = _synthetic_runs(
            primary_arith, primary_date, ce_arith, ce_date,
            dense_arith, dense_date, comp_arith, comp_date, ext=ext,
            target_acc=target_acc, latent_ok=latent_ok)
        summary = summarize_runs(runs)
        summary["integrity_ok"] = integrity
        summary["manifest_ok"] = True
        gates, outcome, details = compute_gates(summary)
        cases[name] = {"gates": gates, "outcome": outcome}
        return gates, outcome, details, summary

    # PASS: all Tier1 + Tier2 true.
    g, o, d, s = _run("pass")
    assert g == {"G0": True, "T1a": True, "T1b": True, "T1c": True,
                 "T1d": True, "T1e": True, "Tier1": True, "Tier2": True}, g
    assert o == "PASS"
    assert s["matched_pair_contingency"][
        f"{PRIMARY_ARM}_vs_ce_final"]["arith"]["counts"]["total"] == 3600
    # TIER1_ONLY: ema_single ties primary on arith -> Tier2 fails.
    runs = _synthetic_runs(0.60, 0.60, 0.45, 0.55, 0.45, 0.55,
                           comparators_arith=0.45, comparators_date=0.55)
    for seed in SEEDS:
        runs["ema_single"][seed] = _synthetic_run(
            "ema_single", 0.60, 0.60, target_acc=0.85)
        runs["ema_single"][seed]["seed"] = seed
    summary = summarize_runs(runs)
    summary["integrity_ok"] = True
    summary["manifest_ok"] = True
    g, o, d = compute_gates(summary)
    assert g["Tier1"] is True and g["Tier2"] is False and o == "TIER1_ONLY"
    cases["tier1_only"] = {"gates": g, "outcome": o}
    # TIER2_ONLY: primary ties ce_final on arith (T1a fails) but beats all
    # JEPA comparators.
    g, o, d, s = _run("tier2_only", primary_arith=0.60, primary_date=0.60,
                      ce_arith=0.60, ce_date=0.60, dense_arith=0.50,
                      dense_date=0.60, comp_arith=0.45, comp_date=0.55)
    assert g["Tier1"] is False and g["Tier2"] is True and o == "TIER2_ONLY"
    # NO-GO: tier1a gap +.02 has CI lower == +.02, strict > fails; tier2
    # also fails because comparators tie at .50? Use primary .52 vs ce .50.
    g, o, d, s = _run("no_go_margin", primary_arith=0.52,
                      ce_arith=0.50, dense_arith=0.50,
                      comp_arith=0.52)
    assert g["T1a"] is False and g["Tier2"] is False and o == "NO-GO"
    # NO-GO: target probe uninformative -> Tier1(e) fails, labelled exactly.
    g, o, d, s = _run("target_uninformative", target_acc=0.15,
                      comp_arith=0.60)
    assert g["T1e"] is False and g["Tier1"] is False and o == "NO-GO"
    assert d["T1e"]["target_probe_label"] == "target view uninformative"
    # NO-GO: date non-inferiority fails (primary date - ce date = -0.05).
    g, o, d, s = _run("date_fail", primary_date=0.50, ce_date=0.55,
                      dense_date=0.55, comp_date=0.55, comp_arith=0.60)
    assert g["T1c"] is False and o == "NO-GO"
    # NO-GO: health extraction fails.
    g, o, d, s = _run("health_extraction_fail", ext=0.90, comp_arith=0.60)
    assert g["T1d"] is False and o == "NO-GO"
    # NO-GO: latent collapse fails.
    g, o, d, s = _run("health_latent_fail", latent_ok=False,
                      comp_arith=0.60)
    assert g["T1d"] is False and o == "NO-GO"
    # NO-GO: integrity fails even if all tiers true.
    g, o, d, s = _run("integrity_fail", integrity=False)
    assert g["G0"] is False and o == "NO-GO"
    return {"self_test": "ok", "cases": cases,
            "paired_t_crit": T_CRIT_975_DF9, "n_seeds": N_SEEDS}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", default="")
    parser.add_argument("--out", default="")
    parser.add_argument("--manifest", default=str(r17eval.E13_MANIFEST_PATH))
    parser.add_argument("--data-dir", default=str(r1.DATA_DIR))
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        print(json.dumps(run_self_test(), indent=2))
        return 0
    if not args.artifacts or not args.out:
        parser.error("--artifacts and --out are required unless --self-test")

    manifest, manifest_problems = verify_manifest(args.manifest)
    runs, run_problems = load_runs(args.artifacts)
    problems = list(manifest_problems) + list(run_problems)
    summary = {
        "round": ROUND,
        "prereg": "docs/JEPA_APPLIED_ROUND17_PREREG.md",
        "eval_sha256": EXPECTED_EVAL_SHA,
        "manifest": EXPECTED_MANIFEST_REL,
        "manifest_sha256": EXPECTED_MANIFEST_SHA,
        "aug_manifest": "research/jepa_applied_round5_aug_manifest.json",
        "aug_manifest_sha256": EXPECTED_AUG_MANIFEST_SHA,
        "aug_canonical_sha256": EXPECTED_AUG_CANONICAL_SHA,
        "arms": list(ARMS),
        "seeds": list(SEEDS),
        "primary_arm": PRIMARY_ARM,
        "models": {},
        "problems": problems,
        "integrity_ok": not problems,
        "manifest_ok": not manifest_problems,
        "baselines": {},
    }
    eval_by_family = None
    if not problems:
        try:
            provenance = r17eval.verify_e13_manifest(
                manifest, Path(args.data_dir),
                expected_manifest_sha=EXPECTED_MANIFEST_SHA,
                expected_canonical_sha=EXPECTED_EVAL_SHA)
            eval_by_family = provenance["examples"]
            recomputed = provenance["canonical_eval_sha256"]
            if recomputed != EXPECTED_EVAL_SHA:
                problems.append(
                    f"recomputed E13 eval sha {recomputed} != "
                    f"{EXPECTED_EVAL_SHA}")
            for key, want in EXPECTED_INPUT_SHAS.items():
                got = provenance["source_shas"].get(key)
                if got != want:
                    problems.append(
                        f"source input sha {key}={got} != {want}")
            if not problems:
                problems.extend(verify_run_family_ids(runs, eval_by_family))
        except Exception as exc:  # noqa: BLE001
            problems.append(f"frozen E13 eval verification failed: {exc}")
    summary["problems"] = problems
    summary["integrity_ok"] = not problems
    summary["manifest_ok"] = not manifest_problems
    if problems:
        print(json.dumps(summary, indent=2))
        return 1
    summary["baselines"] = frozen_baselines(eval_by_family)
    summary.update(summarize_runs(runs))
    gates, outcome, details = compute_gates(summary)
    summary["gates"] = gates
    summary["gate_details"] = details
    summary["outcome"] = outcome
    summary["target_view_label"] = details["T1e"]["target_probe_label"]
    summary["consumed_eval"] = "E13"
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(
        (json.dumps(summary, indent=2, ensure_ascii=False) + "\n").encode(
            "utf-8"))
    print(json.dumps({
        "round": ROUND,
        "gates": gates, "outcome": outcome,
        "target_view_label": summary["target_view_label"],
        "tier1": details["T1a"], "tier1_date": details["T1c"],
        "tier2": details["Tier2"]["subset"],
    }, indent=2))
    for arm in ARMS:
        row = summary["models"][arm]
        print(
            arm,
            "params=", row["params"][0],
            "frozen_target=", row["frozen_target_params"][0],
            "seconds=", row["seconds_mean"],
            "exact=", {f: row["families"][f]["exact"]["mean"]
                       for f in FAMILIES},
            "extraction=", {f: row["families"][f]["extraction_rate"]["mean"]
                            for f in FAMILIES},
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
