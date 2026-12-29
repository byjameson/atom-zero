"""Local fail-closed aggregation and pre-registered gates for the depth-mix residual package.

Supports both frozen phases via ``--config`` or ``--phase ... [--candidate ...]``:

* Phase A ``screen`` (3 runs, seed 20270204): validate all 3 arms, compute
  candidate deltas vs ``modern_muon_8l768_control``, apply the frozen screen
  gate/threshold/tie-break, and report CANDIDATE_SELECTED or NO-GO.
* Phase B ``confirmation`` (2 pre-frozen candidate configs, 6 paired runs on
  seeds 20270205-20270207): validate all 6 paired runs, compute per-seed
  deltas (candidate - control), mean/sd/dz and apply the frozen PASS gate.

Fail-closed: missing/extra/duplicate/malformed/tampered runs, duplicate JSON
keys, frozen config/manifest/hash mismatches, param/config/eval-pin mismatches
all produce NO-DATA (never PASS / never a candidate selection). Exit code is 0
iff ``integrity_ok`` is true (valid PASS/FAIL or valid screen GO/NO-GO), 1 on
NO-DATA/config validation failure/problem. Summary is always written atomically.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import statistics
from datetime import datetime, timezone
from pathlib import Path

try:
    from research.depth_mix_schema import (
        BASELINE_PARAMS,
        CANDIDATE_TO_ARM,
        CONFIRM_THRESHOLD_NATS,
        CONTROL_ARM,
        STATIC_ARM,
        DYNAMIC_ARM,
        EXPECTED_ALL_RUNS_REQUIRED,
        EXPECTED_ARMS,
        EXPECTED_BASE_COMMIT,
        EXPECTED_CANDIDATE,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_HARNESS,
        EXPECTED_NAME,
        EXPECTED_PHASE,
        EXPECTED_SEEDS,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        EXPECTED_TTL_HOURS,
        EXPECTED_WORKSPACE,
        PHASE_KEYS,
        PRACTICAL_TIE_THRESHOLD_NATS,
        SCREEN_KEY,
        SCREEN_THRESHOLD_NATS,
        THRESHOLD_FLOAT_TOL,
        artifact_set_problems,
        config_canonical_sha256,
        expected_run_order_from_cfg,
        expected_run_order_for,
        expected_tokens,
        finite_number,
        frozen_config_problems,
        lf_normalized_sha256,
        load_config_file,
        load_json_strict,
        resolve_config_path,
        run_id_for,
        sha256_bytes,
        source_manifest_sha256,
        validate_config,
        validate_run_artifacts,
    )
except ImportError:  # pragma: no cover - direct script execution
    from depth_mix_schema import (  # type: ignore
        BASELINE_PARAMS,
        CANDIDATE_TO_ARM,
        CONFIRM_THRESHOLD_NATS,
        CONTROL_ARM,
        STATIC_ARM,
        DYNAMIC_ARM,
        EXPECTED_ALL_RUNS_REQUIRED,
        EXPECTED_ARMS,
        EXPECTED_BASE_COMMIT,
        EXPECTED_CANDIDATE,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_HARNESS,
        EXPECTED_NAME,
        EXPECTED_PHASE,
        EXPECTED_SEEDS,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        EXPECTED_TTL_HOURS,
        EXPECTED_WORKSPACE,
        PHASE_KEYS,
        PRACTICAL_TIE_THRESHOLD_NATS,
        SCREEN_KEY,
        SCREEN_THRESHOLD_NATS,
        THRESHOLD_FLOAT_TOL,
        artifact_set_problems,
        config_canonical_sha256,
        expected_run_order_from_cfg,
        expected_run_order_for,
        expected_tokens,
        finite_number,
        frozen_config_problems,
        lf_normalized_sha256,
        load_config_file,
        load_json_strict,
        resolve_config_path,
        run_id_for,
        sha256_bytes,
        source_manifest_sha256,
        validate_config,
        validate_run_artifacts,
    )


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _mean(values):
    vals = [float(v) for v in values if finite_number(v)]
    if len(vals) != len(values) or not vals:
        return None
    return math.fsum(vals) / len(vals)


def _ratio(num, den):
    if not finite_number(num) or not finite_number(den):
        return None
    if float(den) <= 0:
        return None
    value = float(num) / float(den)
    return value if math.isfinite(value) else None


def _sd(values):
    vals = [float(v) for v in values if finite_number(v)]
    if len(vals) != len(values) or len(vals) < 2:
        return None
    return statistics.stdev(vals)


def _dz(mean_delta, sd_delta):
    if mean_delta is None or sd_delta is None or sd_delta <= 0 \
            or not math.isfinite(sd_delta):
        return None
    return mean_delta / sd_delta


def _invalid_config_summary(cfg, cfg_path, artifacts, problems, raw_bytes=None):
    cfg_sha = sha256_file(cfg_path) if cfg_path and cfg_path.is_file() else None
    cfg_lf = lf_normalized_sha256(raw_bytes) if raw_bytes is not None else None
    canon = config_canonical_sha256(cfg) if isinstance(cfg, dict) else None
    manifest = cfg.get("source_manifest") if isinstance(cfg, dict) else None
    manifest_sha = (source_manifest_sha256(manifest)
                    if isinstance(manifest, dict) else None)
    phase_key = cfg.get("phase_key") if isinstance(cfg, dict) else None
    candidate = cfg.get("candidate") if isinstance(cfg, dict) else None
    if phase_key == SCREEN_KEY:
        seeds = list(EXPECTED_SEEDS[SCREEN_KEY])
        arms = list(EXPECTED_ARMS[SCREEN_KEY])
    elif phase_key in PHASE_KEYS:
        seeds = list(EXPECTED_SEEDS[phase_key])
        arms = list(EXPECTED_ARMS[phase_key])
    else:
        seeds = []
        arms = []
    return {
        "schema_version": 1,
        "harness": EXPECTED_HARNESS,
        "phase": cfg.get("phase") if isinstance(cfg, dict) else None,
        "phase_key": phase_key,
        "candidate": candidate,
        "name": cfg.get("name") if isinstance(cfg, dict) else None,
        "round": cfg.get("round") if isinstance(cfg, dict) else None,
        "seeds": seeds,
        "arms": arms,
        "generated_utc": now_utc(),
        "artifacts_dir": str(artifacts),
        "config_path": str(cfg_path) if cfg_path else None,
        "config_sha256": cfg_sha,
        "config_sha256_lf": cfg_lf,
        "config_canonical_sha256": canon,
        "source_manifest_sha256": manifest_sha,
        "config_validation": {
            "ok": False,
            "problems": list(problems),
            "config_sha256_lf_match": (
                cfg_lf == EXPECTED_CONFIG_LF_SHA256.get(phase_key)),
            "config_canonical_sha256_match": (
                canon == EXPECTED_CONFIG_CANONICAL_SHA256.get(phase_key)),
            "source_manifest_sha256_match":
                manifest_sha == EXPECTED_SOURCE_MANIFEST_SHA256,
        },
        "integrity_ok": False,
        "problems": list(problems),
        "runs": {},
        "aggregate": {},
        "overall": {
            "verdict": "NO-DATA",
            "gate_pass": False,
            "selected_candidate": None,
            "no_data_runs": [],
            "no_claim": (
                "Fail-closed NO-DATA summary: configuration failed validation "
                "or could not be loaded; no promotion, selection or claim."),
            "conditions": {
                "config_valid": False,
                "all_runs_valid": False,
            },
        },
        "caveats": [
            "Configuration failed validation or could not be loaded; verdict "
            "is fail-closed NO-DATA."],
        "no_claim": (
            "No result: fail-closed NO-DATA. Not a release, capability, "
            "ASI/RSI or Terminal-Bench claim."),
        "expected_tokens": 400031744,
        "workspace": EXPECTED_WORKSPACE,
        "ttl_hours": None,
    }


def _run_out_record(rec: dict) -> dict:
    return {
        "run_id": rec["run_id"],
        "arm": rec["arm"],
        "seed": rec["seed"],
        "phase": rec.get("phase"),
        "phase_key": rec.get("phase_key"),
        "status": rec["status"],
        "valid": bool(rec["valid"]),
        "problems": rec["problems"],
        "final_eval_loss": rec.get("eval_loss"),
        "eval_metric_key": rec.get("eval_metric_key"),
        "ppl": rec.get("ppl"),
        "bpb": rec.get("bpb"),
        "params": rec.get("params"),
        "params_expected": rec.get("params_expected"),
        "params_match": rec.get("params_match"),
        "capacity_matched": rec.get("capacity_matched"),
        "train_wall_seconds": rec.get("train_wall_seconds"),
        "tok_s": rec.get("tok_s"),
        "peak_memory_mib": rec.get("peak_memory_mib"),
        "peak_gpu_memory_mib": rec.get("peak_gpu_memory_mib"),
        "peak_rss_mb": rec.get("peak_rss_mb"),
        "corpus_sha256": rec.get("corpus_sha256"),
        "eval": rec.get("eval_entry"),
        "run": rec.get("run"),
    }


def _capacity_block(cfg: dict, arm_names: list[str], run_records: list[dict],
                    comparator: str, candidate: str | None) -> dict:
    baseline_params = int(cfg["capacity_match"]["baseline_params"])
    tolerance_pct = float(cfg["capacity_match"]["tolerance_pct"])
    out = {
        "baseline_params": baseline_params,
        "tolerance_pct": tolerance_pct,
        "arms": {
            arm: {
                "expected_params": int(cfg["arms"][arm]["expected_params"]),
                "delta_vs_dense_params": (
                    int(cfg["arms"][arm]["expected_params"]) - baseline_params),
                "delta_vs_dense_pct": (
                    100.0 * (int(cfg["arms"][arm]["expected_params"])
                             - baseline_params) / baseline_params),
            }
            for arm in arm_names
        },
        "all_runs_actual_params_match_expected": all(
            r.get("params") == r.get("params_expected")
            and r.get("capacity_matched") is True for r in run_records),
        "criterion": cfg["capacity_match"]["criterion"],
    }
    if candidate is not None:
        c_params = int(cfg["arms"][comparator]["expected_params"])
        k_params = int(cfg["arms"][candidate]["expected_params"])
        delta = k_params - c_params
        out.update({
            "comparator_arm": comparator,
            "candidate_arm": candidate,
            "comparator_params": c_params,
            "candidate_params": k_params,
            "comparator_delta_vs_dense_params": c_params - baseline_params,
            "comparator_delta_vs_dense_pct": (
                100.0 * (c_params - baseline_params) / baseline_params),
            "candidate_delta_vs_dense_params": k_params - baseline_params,
            "candidate_delta_vs_dense_pct": (
                100.0 * (k_params - baseline_params) / baseline_params),
            "paired_delta_params_candidate_minus_comparator": delta,
            "paired_delta_pct_vs_comparator": (
                100.0 * delta / c_params if c_params > 0 else None),
        })
    return out


def _aggregate_screen(cfg: dict, artifacts: Path, problems: list[str],
                      run_records: list[dict], run_map: dict) -> dict:
    phase_key = SCREEN_KEY
    seeds = [int(s) for s in cfg["seeds"]]
    seed = seeds[0]
    control = run_map[CONTROL_ARM]
    c50 = run_map[STATIC_ARM]
    cef = run_map[DYNAMIC_ARM]
    all_valid = (len(run_records) == 3
                 and all(rec["valid"] for rec in run_records)
                 and len(problems) == 0)
    runs_out = {rec["run_id"]: _run_out_record(rec) for rec in run_records}

    def _arm_stats(rec: dict) -> dict:
        return {
            "arm": rec["arm"],
            "run_id": rec["run_id"],
            "valid": bool(rec["valid"]),
            "eval_loss": rec.get("eval_loss"),
            "ppl": rec.get("ppl"),
            "bpb": rec.get("bpb"),
            "params": rec.get("params"),
            "params_expected": rec.get("params_expected"),
            "capacity_matched": rec.get("capacity_matched"),
            "train_wall_seconds": rec.get("train_wall_seconds"),
            "tok_s": rec.get("tok_s"),
            "peak_memory_mib": rec.get("peak_memory_mib"),
        }

    arms_stats = {
        CONTROL_ARM: _arm_stats(control),
        STATIC_ARM: _arm_stats(c50),
        DYNAMIC_ARM: _arm_stats(cef),
    }
    delta50 = None
    delta_early = None
    passed50 = False
    passed_early = False
    abs_diff = None
    selected_candidate = None
    selected_arm = None
    tie_break_applied = False
    selection_reason = None
    verdict = "NO-DATA"
    gate_pass = False
    if all_valid:
        loss_c = float(control["eval_loss"])
        loss_50 = float(c50["eval_loss"])
        loss_ef = float(cef["eval_loss"])
        delta50 = loss_50 - loss_c
        delta_early = loss_ef - loss_c
        passed50 = delta50 <= SCREEN_THRESHOLD_NATS + THRESHOLD_FLOAT_TOL
        passed_early = delta_early <= SCREEN_THRESHOLD_NATS + THRESHOLD_FLOAT_TOL
        abs_diff = abs(loss_50 - loss_ef)
        if not passed50 and not passed_early:
            verdict = "NO-GO"
            selection_reason = (
                "neither static_vec nor dynamic_scalar reached the -0.01 nats "
                "screen threshold versus control")
        elif passed50 and not passed_early:
            verdict = "CANDIDATE_SELECTED"
            selected_candidate = "static_vec"
            selected_arm = STATIC_ARM
            selection_reason = "only static_vec passed the screen threshold"
        elif passed_early and not passed50:
            verdict = "CANDIDATE_SELECTED"
            selected_candidate = "dynamic_scalar"
            selected_arm = DYNAMIC_ARM
            selection_reason = "only dynamic_scalar passed the screen threshold"
        else:
            verdict = "CANDIDATE_SELECTED"
            if abs_diff <= PRACTICAL_TIE_THRESHOLD_NATS + THRESHOLD_FLOAT_TOL:
                selected_candidate = "static_vec"
                selected_arm = STATIC_ARM
                tie_break_applied = True
                selection_reason = (
                    "both candidates passed; |eval loss difference| <= 0.005 "
                    "nats -> pre-registered practical tie-break chooses "
                    "static_vec (smaller/cleaner constant mixing)")
            elif loss_50 < loss_ef:
                selected_candidate = "static_vec"
                selected_arm = STATIC_ARM
                selection_reason = (
                    "both candidates passed; static_vec has lower screen eval loss")
            else:
                selected_candidate = "dynamic_scalar"
                selected_arm = DYNAMIC_ARM
                selection_reason = (
                    "both candidates passed; dynamic_scalar has lower screen eval loss")
        gate_pass = verdict == "CANDIDATE_SELECTED"
    else:
        verdict = "NO-DATA"

    candidates = {
        "static_vec": {
            "arm": STATIC_ARM,
            "run_id": c50["run_id"],
            "eval_loss": c50.get("eval_loss"),
            "control_eval_loss": control.get("eval_loss"),
            "delta_vs_control_nats": delta50,
            "delta_vs_control_bpb": (
                float(c50["bpb"]) - float(control["bpb"])
                if all_valid and finite_number(c50.get("bpb"))
                and finite_number(control.get("bpb")) else None),
            "threshold_nats": SCREEN_THRESHOLD_NATS,
            "passed": bool(passed50),
        },
        "dynamic_scalar": {
            "arm": DYNAMIC_ARM,
            "run_id": cef["run_id"],
            "eval_loss": cef.get("eval_loss"),
            "control_eval_loss": control.get("eval_loss"),
            "delta_vs_control_nats": delta_early,
            "delta_vs_control_bpb": (
                float(cef["bpb"]) - float(control["bpb"])
                if all_valid and finite_number(cef.get("bpb"))
                and finite_number(control.get("bpb")) else None),
            "threshold_nats": SCREEN_THRESHOLD_NATS,
            "passed": bool(passed_early),
        },
    }
    tie_break = {
        "threshold_nats": PRACTICAL_TIE_THRESHOLD_NATS,
        "choice": "static_vec",
        "applied": bool(tie_break_applied),
        "abs_eval_loss_diff_candidates_nats": abs_diff,
        "rule": cfg["decision"]["tie_break"]["both_pass_rule"],
    }
    aggregate_out = {
        "n_seeds": 1,
        "n_runs_total": len(run_records),
        "n_runs_valid": sum(1 for rec in run_records if rec["valid"]),
        "seed": seed,
        "arm_means": arms_stats,
        "control_eval_loss": control.get("eval_loss"),
        "candidate_eval_losses": {
            "static_vec": c50.get("eval_loss"),
            "dynamic_scalar": cef.get("eval_loss"),
        },
        "candidates": candidates,
        "screen_threshold_nats": SCREEN_THRESHOLD_NATS,
        "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOL,
        "abs_eval_loss_diff_candidates_nats": abs_diff,
        "practical_tie_threshold_nats": PRACTICAL_TIE_THRESHOLD_NATS,
        "tie_break_applied": bool(tie_break_applied),
        "tie_break": tie_break,
        "selected_candidate": selected_candidate,
        "selected_arm": selected_arm,
        "selection_reason": selection_reason,
        "verdict": verdict,
        "gate_pass": bool(gate_pass),
        "params": {rec["arm"]: cfg["arms"][rec["arm"]]["expected_params"]
                   for rec in run_records},
        "capacity_match": _capacity_block(
            cfg, list(EXPECTED_ARMS[phase_key]), run_records, CONTROL_ARM, None),
    }
    conditions = {
        "config_valid": True,
        "all_3_runs_valid": bool(all_valid),
        "static_vec_passed": bool(passed50) if all_valid else False,
        "dynamic_scalar_passed": bool(passed_early) if all_valid else False,
        "candidate_selected": bool(selected_candidate is not None),
    }
    no_claim = str(cfg["decision"]["no_claim"])
    return {
        "schema_version": 1,
        "harness": EXPECTED_HARNESS,
        "round": cfg.get("round"),
        "phase": cfg.get("phase"),
        "phase_key": phase_key,
        "candidate": None,
        "name": cfg.get("name"),
        "seeds": seeds,
        "arms": list(EXPECTED_ARMS[phase_key]),
        "generated_utc": now_utc(),
        "artifacts_dir": str(artifacts),
        "config_path": str(artifacts),  # overwritten by caller
        "config_sha256": None,  # overwritten by caller
        "config_sha256_lf": None,
        "config_canonical_sha256": None,
        "source_manifest_sha256": None,
        "expected_config_sha256_lf": EXPECTED_CONFIG_LF_SHA256[phase_key],
        "expected_config_canonical_sha256":
            EXPECTED_CONFIG_CANONICAL_SHA256[phase_key],
        "expected_source_manifest_sha256": EXPECTED_SOURCE_MANIFEST_SHA256,
        "config_validation": {"ok": True, "problems": []},
        "gate_rule": {
            "all_runs_required": 3,
            "screen_threshold_nats": SCREEN_THRESHOLD_NATS,
            "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOL,
            "tie_break_threshold_nats": PRACTICAL_TIE_THRESHOLD_NATS,
            "tie_break_choice": "static_vec",
            "pass_rule": cfg["decision"]["pass_rule"],
            "no_go_rule": cfg["decision"]["no_go_rule"],
            "no_data_rule": cfg["decision"]["no_data_rule"],
            "candidate_selection": cfg["decision"]["candidate_selection"],
        },
        "integrity_ok": not problems,
        "problems": problems,
        "runs": runs_out,
        "per_arm": arms_stats,
        "aggregate": aggregate_out,
        "overall": {
            "verdict": verdict,
            "gate_pass": bool(gate_pass),
            "selected_candidate": selected_candidate,
            "selected_arm": selected_arm,
            "tie_break_applied": bool(tie_break_applied),
            "tie_break": tie_break,
            "selection_reason": selection_reason,
            "conditions": conditions,
            "no_data_runs": [rec["run_id"] for rec in run_records
                             if not rec["valid"]],
            "no_claim": no_claim,
        },
        "caveats": list(cfg["decision"].get("caveats", [])),
        "no_claim": no_claim,
        "capacity_match": cfg.get("capacity_match"),
        "source_manifest": cfg.get("source_manifest"),
        "base_commit": cfg.get("base_commit"),
        "expected_tokens": expected_tokens(cfg),
        "workspace": EXPECTED_WORKSPACE,
        "ttl_hours": EXPECTED_TTL_HOURS[phase_key],
    }


def _aggregate_confirmation(cfg: dict, artifacts: Path, problems: list[str],
                            run_records: list[dict], run_map: dict) -> dict:
    phase_key = cfg["phase_key"]
    seeds = [int(s) for s in cfg["seeds"]]
    comparator = CONTROL_ARM
    candidate = str(cfg["decision"]["candidate_arm"])
    cand_name = str(cfg["decision"]["candidate"])
    threshold = float(cfg["decision"]["mean_delta_threshold_nats"])
    no_claim = str(cfg["decision"]["no_claim"])
    all_valid = (len(run_records) == EXPECTED_ALL_RUNS_REQUIRED[phase_key]
                 and all(rec["valid"] for rec in run_records)
                 and len(problems) == 0)
    runs_out = {rec["run_id"]: _run_out_record(rec) for rec in run_records}
    seeds_out: dict[str, dict] = {}
    per_seed_deltas: list[float | None] = []
    for seed in seeds:
        base = run_map[comparator][seed]
        cand = run_map[candidate][seed]
        both_valid = bool(base["valid"] and cand["valid"])
        delta = None
        delta_negative = None
        delta_bpb = None
        wall_ratio = None
        tok_s_ratio = None
        peak_ratio = None
        if both_valid:
            delta = float(cand["eval_loss"]) - float(base["eval_loss"])
            delta_negative = delta < 0.0
            if finite_number(base.get("bpb")) and finite_number(cand.get("bpb")):
                delta_bpb = float(cand["bpb"]) - float(base["bpb"])
            wall_ratio = _ratio(cand.get("train_wall_seconds"),
                                base.get("train_wall_seconds"))
            tok_s_ratio = _ratio(cand.get("tok_s"), base.get("tok_s"))
            peak_ratio = _ratio(cand.get("peak_memory_mib"),
                                base.get("peak_memory_mib"))
        per_seed_deltas.append(delta)
        seeds_out[str(seed)] = {
            "seed": seed,
            "status": "VALID" if both_valid else "NO-DATA",
            "both_runs_valid": both_valid,
            "comparator_run_id": base["run_id"],
            "candidate_run_id": cand["run_id"],
            "comparator_arm": comparator,
            "candidate_arm": candidate,
            "baseline_eval_loss": base.get("eval_loss") if both_valid else None,
            "comparator_eval_loss": base.get("eval_loss") if both_valid else None,
            "candidate_eval_loss": cand.get("eval_loss") if both_valid else None,
            "delta_candidate_minus_comparator_nats": delta,
            "delta_candidate_minus_baseline_nats": delta,
            "delta_negative": delta_negative,
            "comparator_bpb": base.get("bpb") if both_valid else None,
            "candidate_bpb": cand.get("bpb") if both_valid else None,
            "delta_bpb_candidate_minus_comparator": delta_bpb,
            "comparator_ppl": base.get("ppl") if both_valid else None,
            "candidate_ppl": cand.get("ppl") if both_valid else None,
            "comparator_wall_seconds": (
                base.get("train_wall_seconds") if both_valid else None),
            "candidate_wall_seconds": (
                cand.get("train_wall_seconds") if both_valid else None),
            "wall_ratio_candidate_over_comparator": wall_ratio,
            "comparator_tok_s": base.get("tok_s") if both_valid else None,
            "candidate_tok_s": cand.get("tok_s") if both_valid else None,
            "tok_s_ratio_candidate_over_comparator": tok_s_ratio,
            "comparator_peak_memory_mib": (
                base.get("peak_memory_mib") if both_valid else None),
            "candidate_peak_memory_mib": (
                cand.get("peak_memory_mib") if both_valid else None),
            "peak_memory_ratio_candidate_over_comparator": peak_ratio,
            "params": {
                comparator: base.get("params") if both_valid else None,
                candidate: cand.get("params") if both_valid else None,
            },
        }
    valid_deltas = [d for d in per_seed_deltas if finite_number(d)]
    n_valid_seeds = len(valid_deltas)
    mean_delta = _mean(valid_deltas) if valid_deltas else None
    sd_delta = _sd(valid_deltas)
    min_delta = min(valid_deltas) if valid_deltas else None
    max_delta = max(valid_deltas) if valid_deltas else None
    dz = _dz(mean_delta, sd_delta)
    all_deltas_negative = (
        all_valid and len(valid_deltas) == len(seeds)
        and all(float(d) < 0.0 for d in valid_deltas))
    mean_lte_threshold = (
        all_valid and len(valid_deltas) == len(seeds)
        and mean_delta is not None
        and mean_delta <= threshold + THRESHOLD_FLOAT_TOL)
    gate_pass = bool(all_valid and all_deltas_negative and mean_lte_threshold)
    verdict = ("PASS" if gate_pass else "FAIL") if all_valid else "NO-DATA"

    base_recs = [run_map[comparator][s] for s in seeds]
    cand_recs = [run_map[candidate][s] for s in seeds]

    def _col_mean(recs, key):
        return _mean([r.get(key) for r in recs if r["valid"]])

    mean_base_loss = _col_mean(base_recs, "eval_loss")
    mean_cand_loss = _col_mean(cand_recs, "eval_loss")
    mean_base_bpb = _col_mean(base_recs, "bpb")
    mean_cand_bpb = _col_mean(cand_recs, "bpb")
    mean_base_ppl = _col_mean(base_recs, "ppl")
    mean_cand_ppl = _col_mean(cand_recs, "ppl")
    mean_base_wall = _col_mean(base_recs, "train_wall_seconds")
    mean_cand_wall = _col_mean(cand_recs, "train_wall_seconds")
    mean_base_tok_s = _col_mean(base_recs, "tok_s")
    mean_cand_tok_s = _col_mean(cand_recs, "tok_s")
    mean_base_peak = _col_mean(base_recs, "peak_memory_mib")
    mean_cand_peak = _col_mean(cand_recs, "peak_memory_mib")
    mean_bpb_delta = (mean_cand_bpb - mean_base_bpb
                      if mean_base_bpb is not None
                      and mean_cand_bpb is not None else None)
    mean_rel_delta_pct = (
        100.0 * mean_delta / mean_base_loss
        if mean_delta is not None and mean_base_loss is not None
        and mean_base_loss > 0 else None)
    capacity_out = _capacity_block(
        cfg, list(EXPECTED_ARMS[phase_key]), run_records, comparator, candidate)
    aggregate_out = {
        "n_seeds": len(seeds),
        "n_runs_total": len(run_records),
        "n_runs_valid": sum(1 for rec in run_records if rec["valid"]),
        "n_seeds_valid": n_valid_seeds,
        "per_seed_deltas_nats": per_seed_deltas,
        "mean_delta_nats": mean_delta,
        "sd_delta_nats": sd_delta,
        "sd_method": "sample standard deviation (ddof=1)",
        "min_delta_nats": min_delta,
        "max_delta_nats": max_delta,
        "all_deltas_negative": all_deltas_negative,
        "mean_delta_lte_threshold": mean_lte_threshold,
        "threshold_nats": threshold,
        "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOL,
        "paired_effect_size_dz": dz,
        "paired_effect_size_note": (
            "Cohen's dz = mean(delta)/sample_sd(delta); None if sd == 0 or "
            "fewer than 2 deltas"),
        "mean_delta_percent_of_mean_comparator": mean_rel_delta_pct,
        "mean_comparator_eval_loss": mean_base_loss,
        "mean_candidate_eval_loss": mean_cand_loss,
        "mean_baseline_eval_loss": mean_base_loss,
        "comparator_arm": comparator,
        "candidate_arm": candidate,
        "candidate": cand_name,
        "mean_delta_bpb": mean_bpb_delta,
        "mean_comparator_bpb": mean_base_bpb,
        "mean_candidate_bpb": mean_cand_bpb,
        "mean_baseline_bpb": mean_base_bpb,
        "mean_comparator_ppl": mean_base_ppl,
        "mean_candidate_ppl": mean_cand_ppl,
        "mean_baseline_ppl": mean_base_ppl,
        "mean_comparator_wall_seconds": mean_base_wall,
        "mean_candidate_wall_seconds": mean_cand_wall,
        "mean_baseline_wall_seconds": mean_base_wall,
        "mean_wall_ratio_candidate_over_comparator":
            _ratio(mean_cand_wall, mean_base_wall),
        "mean_wall_ratio_candidate_over_baseline":
            _ratio(mean_cand_wall, mean_base_wall),
        "mean_comparator_tok_s": mean_base_tok_s,
        "mean_candidate_tok_s": mean_cand_tok_s,
        "mean_baseline_tok_s": mean_base_tok_s,
        "mean_tok_s_ratio_candidate_over_comparator":
            _ratio(mean_cand_tok_s, mean_base_tok_s),
        "mean_tok_s_ratio_candidate_over_baseline":
            _ratio(mean_cand_tok_s, mean_base_tok_s),
        "mean_comparator_peak_memory_mib": mean_base_peak,
        "mean_candidate_peak_memory_mib": mean_cand_peak,
        "mean_peak_memory_ratio_candidate_over_comparator":
            _ratio(mean_cand_peak, mean_base_peak),
        "params": {
            comparator: int(cfg["arms"][comparator]["expected_params"]),
            candidate: int(cfg["arms"][candidate]["expected_params"]),
        },
        "capacity_match": capacity_out,
        "gate_pass": gate_pass,
        "wall_tok_s_mem_note": (
            "wall time, tok/s and peak memory are descriptive only, not gate "
            "inputs"),
    }
    conditions = {
        "config_valid": True,
        "all_6_runs_valid": bool(all_valid),
        "all_3_per_seed_deltas_negative": bool(all_deltas_negative),
        "mean_delta_lte_minus_0_01": bool(mean_lte_threshold),
    }
    return {
        "schema_version": 1,
        "harness": EXPECTED_HARNESS,
        "round": cfg.get("round"),
        "phase": cfg.get("phase"),
        "phase_key": phase_key,
        "candidate": cand_name,
        "name": cfg.get("name"),
        "seeds": seeds,
        "arms": list(EXPECTED_ARMS[phase_key]),
        "comparator_arm": comparator,
        "candidate_arm": candidate,
        "generated_utc": now_utc(),
        "artifacts_dir": str(artifacts),
        "config_path": str(artifacts),  # overwritten by caller
        "config_sha256": None,  # overwritten by caller
        "config_sha256_lf": None,
        "config_canonical_sha256": None,
        "source_manifest_sha256": None,
        "expected_config_sha256_lf": EXPECTED_CONFIG_LF_SHA256[phase_key],
        "expected_config_canonical_sha256":
            EXPECTED_CONFIG_CANONICAL_SHA256[phase_key],
        "expected_source_manifest_sha256": EXPECTED_SOURCE_MANIFEST_SHA256,
        "config_validation": {"ok": True, "problems": []},
        "gate_rule": {
            "all_runs_required": 6,
            "seeds_required": 3,
            "comparator_arm": comparator,
            "candidate_arm": candidate,
            "require_all_per_seed_deltas_negative": True,
            "mean_delta_threshold_nats": threshold,
            "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOL,
            "pass_rule": cfg["decision"]["pass_rule"],
            "fail_rule": cfg["decision"]["fail_rule"],
            "no_data_rule": cfg["decision"]["no_data_rule"],
        },
        "integrity_ok": not problems,
        "problems": problems,
        "runs": runs_out,
        "per_seed": seeds_out,
        "per_seed_deltas": per_seed_deltas,
        "aggregate": aggregate_out,
        "overall": {
            "verdict": verdict,
            "gate_pass": gate_pass,
            "conditions": conditions,
            "no_data_runs": [rec["run_id"] for rec in run_records
                             if not rec["valid"]],
            "no_claim": no_claim,
        },
        "caveats": list(cfg["decision"].get("caveats", [])),
        "no_claim": no_claim,
        "capacity_match": cfg.get("capacity_match"),
        "source_manifest": cfg.get("source_manifest"),
        "base_commit": cfg.get("base_commit"),
        "expected_tokens": expected_tokens(cfg),
        "workspace": EXPECTED_WORKSPACE,
        "ttl_hours": EXPECTED_TTL_HOURS[phase_key],
    }


def aggregate(artifacts_dir: str | Path,
              config_path: str | Path | None = None
              ) -> tuple[dict, list[str]]:
    """Aggregate phase artifacts and return ``(summary, problems)``."""
    artifacts = Path(artifacts_dir)
    cfg_path = Path(config_path) if config_path is not None else None
    problems: list[str] = []
    raw_bytes = None
    cfg_err = None
    if cfg_path is None:
        cfg_err = "config not supplied"
        cfg = None
    elif not cfg_path.is_file():
        cfg_err = f"config not found: {cfg_path}"
        cfg = None
    else:
        try:
            raw_bytes = cfg_path.read_bytes()
        except Exception as exc:  # noqa: BLE001
            raw_bytes = None
            cfg_err = f"cannot read config bytes {cfg_path}: {exc!r}"
        if cfg_err is None:
            cfg, cfg_err = load_config_file(cfg_path)
    cfg_validation_problems: list[str] = []
    if cfg_err:
        problems.append(cfg_err)
    elif isinstance(cfg, dict) and raw_bytes is not None:
        cfg_validation_problems = validate_config(cfg)
        cfg_validation_problems.extend(
            p for p in frozen_config_problems(cfg, raw_bytes)
            if p not in cfg_validation_problems)
        problems.extend(cfg_validation_problems)
    elif cfg is not None:
        problems.append("config is not a JSON object")
        cfg = None
    config_ok = (not cfg_err and not cfg_validation_problems
                 and isinstance(cfg, dict))
    if not config_ok:
        return _invalid_config_summary(
            cfg, cfg_path, artifacts, list(problems),
            raw_bytes=raw_bytes), problems

    assert raw_bytes is not None and cfg_path is not None
    phase_key = cfg["phase_key"]
    cfg_sha_raw = sha256_file(cfg_path)
    cfg_sha_lf = lf_normalized_sha256(raw_bytes)
    cfg_sha_canon = config_canonical_sha256(cfg)
    manifest_sha = source_manifest_sha256(cfg["source_manifest"])
    if (cfg_sha_lf != EXPECTED_CONFIG_LF_SHA256[phase_key]
            or cfg_sha_canon != EXPECTED_CONFIG_CANONICAL_SHA256[phase_key]
            or manifest_sha != EXPECTED_SOURCE_MANIFEST_SHA256):
        problems.append("frozen config/manifest SHA-256 mismatch")

    problems.extend(artifact_set_problems(artifacts, cfg))
    expected_order = expected_run_order_from_cfg(cfg)
    run_records: list[dict] = []
    index: dict[str, dict] = {}
    for arm_name, seed in expected_order:
        rid = run_id_for(arm_name, seed)
        rec = validate_run_artifacts(cfg, arm_name, seed, artifacts / rid)
        run_records.append(rec)
        index[rid] = rec
        problems.extend(rec["problems"])

    if phase_key == SCREEN_KEY:
        run_map = {rec["arm"]: rec for rec in run_records}
        summary = _aggregate_screen(cfg, artifacts, problems, run_records,
                                    run_map)
    else:
        run_map = {
            arm: {seed: index[run_id_for(arm, seed)]
                  for a, seed in expected_order if a == arm}
            for arm in EXPECTED_ARMS[phase_key]
        }
        summary = _aggregate_confirmation(cfg, artifacts, problems,
                                          run_records, run_map)

    summary.update({
        "config_path": str(cfg_path),
        "config_sha256": cfg_sha_raw,
        "config_sha256_lf": cfg_sha_lf,
        "config_canonical_sha256": cfg_sha_canon,
        "source_manifest_sha256": manifest_sha,
        "config_validation": {
            "ok": True,
            "problems": [],
            "config_sha256_lf_match": (
                cfg_sha_lf == EXPECTED_CONFIG_LF_SHA256[phase_key]),
            "config_canonical_sha256_match": (
                cfg_sha_canon == EXPECTED_CONFIG_CANONICAL_SHA256[phase_key]),
            "source_manifest_sha256_match":
                manifest_sha == EXPECTED_SOURCE_MANIFEST_SHA256,
        },
        "integrity_ok": not problems,
    })
    # Re-derive overall verdict fail-closed if extra/config problems exist but
    # all runs were individually valid; integrity_ok false must never select
    # or PASS.
    if problems:
        summary["overall"]["verdict"] = "NO-DATA"
        summary["overall"]["gate_pass"] = False
        if phase_key == SCREEN_KEY:
            summary["overall"]["selected_candidate"] = None
            summary["overall"]["selected_arm"] = None
            summary["overall"]["tie_break_applied"] = False
            summary["overall"]["tie_break"]["applied"] = False
            summary["overall"]["selection_reason"] = (
                "fail-closed NO-DATA due to validation/artifact problems")
            cond = summary["overall"]["conditions"]
            cond["static_vec_passed"] = False
            cond["dynamic_scalar_passed"] = False
            cond["candidate_selected"] = False
            summary["aggregate"]["selected_candidate"] = None
            summary["aggregate"]["selected_arm"] = None
            summary["aggregate"]["verdict"] = "NO-DATA"
            summary["aggregate"]["gate_pass"] = False
            summary["aggregate"]["tie_break_applied"] = False
            summary["aggregate"]["tie_break"]["applied"] = False
            summary["aggregate"]["selection_reason"] = (
                "fail-closed NO-DATA due to validation/artifact problems")
        else:
            summary["overall"]["conditions"][
                "all_3_per_seed_deltas_negative"] = False
            summary["overall"]["conditions"][
                "mean_delta_lte_minus_0_01"] = False
            summary["aggregate"]["gate_pass"] = False
    return summary, problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--artifacts", required=True,
                    help="phase artifacts dir containing <arm>_s<seed>/"
                         "{run.json,eval.json}")
    ap.add_argument("--out", required=True, help="summary JSON output path")
    ap.add_argument("--config", default=None,
                    help="frozen phase config JSON (optional if phase/candidate "
                         "given)")
    ap.add_argument("--phase", choices=("screen", "confirmation"), default=None)
    ap.add_argument("--candidate", choices=("static_vec", "dynamic_scalar"),
                    default=None)
    args = ap.parse_args(argv)
    here = Path(__file__).resolve().parent
    try:
        cfg_path, _phase_key = resolve_config_path(
            args.phase, args.candidate, args.config, here)
    except Exception as exc:  # noqa: BLE001
        print(f"config resolution failed: {exc}", flush=True)
        return 2

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    for stale in (out, tmp):
        if stale.exists():
            stale.unlink()
    try:
        summary, problems = aggregate(args.artifacts,
                                      config_path=cfg_path)
        tmp.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8")
        os.replace(tmp, out)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise
    agg = summary.get("aggregate", {})
    print(json.dumps({
        "out": str(out),
        "harness": summary.get("harness"),
        "phase": summary.get("phase"),
        "phase_key": summary.get("phase_key"),
        "candidate": summary.get("candidate"),
        "name": summary.get("name"),
        "seeds": summary.get("seeds"),
        "integrity_ok": summary["integrity_ok"],
        "problems": problems,
        "overall": summary["overall"],
        "aggregate": {
            k: agg.get(k) for k in (
                "mean_delta_nats", "sd_delta_nats", "min_delta_nats",
                "max_delta_nats", "per_seed_deltas_nats",
                "paired_effect_size_dz", "mean_comparator_eval_loss",
                "mean_candidate_eval_loss", "selected_candidate",
                "selected_arm", "selection_reason", "tie_break",
                "tie_break_applied", "abs_eval_loss_diff_candidates_nats",
                "control_eval_loss", "candidate_eval_losses",
                "candidates", "gate_pass")
            if k in agg
        },
    }, indent=2, sort_keys=True, default=str))
    return 0 if summary["integrity_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
