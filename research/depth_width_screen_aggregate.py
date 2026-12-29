"""Local fail-closed aggregation and pre-registered depth/width screen gate.

Reads per-run ``artifacts/<arm>_s<seed>/{run.json,eval.json}`` produced by
``research/depth_width_screen_runner.py`` for three arms
(``modern_muon_8l768_control`` control plus ``modern_muon_12l640`` and
``modern_muon_6l896`` depth arms) on four fresh seeds 20270115-20270118
(12 runs total), validates them fail-closed against the frozen config
(including frozen config SHA-256, source manifest SHA-256, per-run
identity/order/CLI/corpus/optimizer/config/checkpoint metadata, extra artifact
directories and duplicate/missing runs), computes paired per-seed deltas
``candidate - paired control`` and descriptive statistics, and applies the
frozen decision rule:

  Integrity requires all 12 expected runs VALID, no missing/extra/corrupt/
  invalid artifacts and a valid frozen config. For each depth arm:
  PROMOTED iff integrity_ok AND all 4 per-seed deltas < -1e-12 (strictly
  negative with 1e-12 tolerance) AND mean(delta) <= -0.01 + 1e-12 nats;
  otherwise NO-GO. Any integrity problem => fail-closed NO-DATA, never
  PROMOTED. If both depth arms PROMOTE, the overall winner is the arm with
  lower mean eval loss; when |mean difference| <= 0.005 nats the frozen
  tie-break prefers lower mean wall-clock seconds, then lower expected params,
  then frozen depth-arm order. If neither promotes, CONTROL_RETAINED. This is
  a fixed-threshold screening/non-inferiority-style comparison, not a
  significance claim; no multiplicity adjustment; wall/tok_s/peak memory are
  descriptive context only except the pre-registered tie-break.

Exit code convention: 0 when ``integrity_ok`` is true (complete validated data,
whether PROMOTED or CONTROL_RETAINED), 1 on NO-DATA / config validation
failure / any integrity problem. Summary is always written atomically (stale
--out/tmp removed first, tmp + os.replace).

Usage:
  python research/depth_width_screen_aggregate.py \
    --artifacts DIR --config CONFIG.json --out SUMMARY.json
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
    from research.depth_width_screen_schema import (
        CONTROL_ARM,
        DEPTH_ARMS,
        EXPECTED_ALL_RUNS_REQUIRED,
        EXPECTED_ARMS,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_HARNESS,
        EXPECTED_NAME,
        EXPECTED_PARAMS,
        EXPECTED_ROUND,
        EXPECTED_SEEDS,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        EXPECTED_TTL_HOURS,
        EXPECTED_WORKSPACE,
        MEAN_DELTA_THRESHOLD_NATS,
        NEGATIVE_DELTA_TOLERANCE_NATS,
        TIE_BREAK_MAX_MEAN_LOSS_DIFF_NATS,
        THRESHOLD_FLOAT_TOLERANCE_NATS,
        config_canonical_sha256,
        expected_tokens,
        finite_number,
        frozen_config_problems,
        lf_normalized_sha256,
        run_id_for,
        source_manifest_sha256,
        validate_config,
        validate_run_artifacts,
    )
except ImportError:  # pragma: no cover - direct script execution
    from depth_width_screen_schema import (  # type: ignore
        CONTROL_ARM,
        DEPTH_ARMS,
        EXPECTED_ALL_RUNS_REQUIRED,
        EXPECTED_ARMS,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_HARNESS,
        EXPECTED_NAME,
        EXPECTED_PARAMS,
        EXPECTED_ROUND,
        EXPECTED_SEEDS,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        EXPECTED_TTL_HOURS,
        EXPECTED_WORKSPACE,
        MEAN_DELTA_THRESHOLD_NATS,
        NEGATIVE_DELTA_TOLERANCE_NATS,
        TIE_BREAK_MAX_MEAN_LOSS_DIFF_NATS,
        THRESHOLD_FLOAT_TOLERANCE_NATS,
        config_canonical_sha256,
        expected_tokens,
        finite_number,
        frozen_config_problems,
        lf_normalized_sha256,
        run_id_for,
        source_manifest_sha256,
        validate_config,
        validate_run_artifacts,
    )

DEFAULT_NO_CLAIM = (
    "Pre-registered 4-seed paired depth/width capacity-reallocation screen "
    "only: a PROMOTED depth arm is a fixed-threshold screening result that "
    "its frozen 4-seed mean paired delta is <= -0.01 nats with all 4 per-seed "
    "deltas < 0 versus the paired 8L/768 Modern+Muon control on these seeds; "
    "it is not a significance test, includes no multiplicity adjustment, "
    "and is not a release, capability, ASI/RSI or Terminal-Bench claim."
)
RULE_TEXT = (
    "For each depth arm independently: PROMOTED iff integrity_ok (all 12 "
    "expected runs VALID with exact frozen params/config/seed/harness/"
    "optimizer/CLI/corpus/eval pins) AND all 4 per-seed deltas "
    "delta_s = candidate - paired control < -1e-12 nats AND mean(delta_s) "
    "<= -0.01 + 1e-12 nats; otherwise NO-GO. Any integrity failure => "
    "NO-DATA, never PROMOTED. If both depth arms PROMOTE, overall winner = "
    "lower mean eval loss, with the frozen tie-break when |mean difference| "
    "<= 0.005 nats: lower mean wall-clock seconds, then lower expected params, "
    "then frozen depth-arm order. If neither promotes => CONTROL_RETAINED. "
    "Fixed-threshold screening comparison only, not a significance test; no "
    "multiplicity adjustment; throughput/wall/peak memory are descriptive "
    "(except the pre-registered tie-break)."
)
TIE_BREAK_MAX_DIFF = TIE_BREAK_MAX_MEAN_LOSS_DIFF_NATS


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _mean(values):
    vals = []
    for v in values:
        if not finite_number(v):
            return None
        vals.append(float(v))
    if not vals:
        return None
    return math.fsum(vals) / len(vals)


def _ratio(num, den):
    if not finite_number(num) or not finite_number(den):
        return None
    if float(den) <= 0:
        return None
    value = float(num) / float(den)
    return value if math.isfinite(value) else None


def expected_run_order_from_cfg(cfg: dict) -> list[tuple[str, int]]:
    return [(str(item["arm"]), int(item["seed"]))
            for item in cfg["run_order"]]


def _base_gate_rule(cfg: dict) -> dict:
    decision = (cfg or {}).get("decision", {}) \
        if isinstance(cfg, dict) else {}
    return {
        "all_runs_required": EXPECTED_ALL_RUNS_REQUIRED,
        "seeds_required": len(EXPECTED_SEEDS),
        "control_arm": CONTROL_ARM,
        "depth_arms": list(DEPTH_ARMS),
        "arms": list(EXPECTED_ARMS),
        "primary_contrast": decision.get("primary_contrast"),
        "mean_delta_threshold_nats": MEAN_DELTA_THRESHOLD_NATS,
        "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOLERANCE_NATS,
        "negative_delta_float_tolerance_nats":
            NEGATIVE_DELTA_TOLERANCE_NATS,
        "require_all_per_seed_deltas_negative": True,
        "tie_break_max_mean_loss_diff_nats": TIE_BREAK_MAX_DIFF,
        "tie_break_rule": decision.get("tie_break_rule"),
        "promote_rule": decision.get("promote_rule"),
        "fail_rule": decision.get("fail_rule"),
        "no_data_rule": decision.get("no_data_rule"),
        "not_a_significance_test": True,
        "no_multiplicity_adjustment": True,
        "throughput_is_gate_input": False,
        "rule": RULE_TEXT,
    }


def _empty_contrast(arm_name: str, cfg: dict | None = None,
                    decision: str = "NO-DATA") -> dict:
    arm_cfg = ((cfg or {}).get("arms", {}).get(arm_name, {})
               if isinstance(cfg, dict) else {})
    return {
        "arm": arm_name,
        "role": arm_cfg.get("role", "depth_candidate"),
        "model": arm_cfg.get("model"),
        "params": arm_cfg.get("expected_params"),
        "params_expected": arm_cfg.get("expected_params"),
        "verdict": decision,
        "decision": decision,
        "status": decision,
        "promoted": decision == "PROMOTED",
        "no_go": decision == "NO-GO",
        "gate_pass": False,
        "mean_delta_threshold_nats": MEAN_DELTA_THRESHOLD_NATS,
        "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOLERANCE_NATS,
        "negative_delta_float_tolerance_nats": NEGATIVE_DELTA_TOLERANCE_NATS,
        "per_seed_deltas_nats": [],
        "per_seed": {},
        "n_seeds_valid": 0,
        "mean_delta_nats": None,
        "sd_delta_nats": None,
        "sd_method": "sample standard deviation (ddof=1)",
        "paired_effect_size_dz": None,
        "dz": None,
        "min_delta_nats": None,
        "max_delta_nats": None,
        "mean_control_eval_loss": None,
        "mean_candidate_eval_loss": None,
        "conditions": {
            "integrity_ok": False,
            "all_runs_valid": False,
            "all_four_seeds_valid": False,
            "all_per_seed_deltas_strictly_negative": False,
            "mean_delta_lte_threshold": False,
        },
        "descriptive_context": {
            "gate_inputs": False,
            "note": ("Wall/tok_s/peak memory are descriptive context only "
                     "(except the pre-registered tie-break when both depth "
                     "arms PROMOTE within 0.005 nats)."),
        },
    }


def _empty_control_summary(cfg: dict | None = None) -> dict:
    arm_cfg = ((cfg or {}).get("arms", {}).get(CONTROL_ARM, {})
               if isinstance(cfg, dict) else {})
    return {
        "arm": CONTROL_ARM,
        "model": arm_cfg.get("model"),
        "params": arm_cfg.get("expected_params"),
        "params_expected": arm_cfg.get("expected_params"),
        "mean_eval_loss_nats": None,
        "mean_bpb": None,
        "mean_ppl": None,
        "mean_wall_seconds": None,
        "mean_tok_s": None,
        "mean_peak_memory_mib": None,
        "mean_peak_gpu_memory_mib": None,
        "mean_peak_rss_mb": None,
        "n_seeds_valid": 0,
        "per_seed": {},
    }


def _invalid_config_summary(cfg, cfg_path, artifacts, problems,
                            raw_bytes=None) -> dict:
    cfg_sha = (sha256_file(cfg_path)
               if cfg_path and cfg_path.is_file() else None)
    cfg_lf = (lf_normalized_sha256(raw_bytes)
              if raw_bytes is not None else None)
    canon = (config_canonical_sha256(cfg)
             if isinstance(cfg, dict) else None)
    manifest = cfg.get("source_manifest") if isinstance(cfg, dict) else None
    manifest_sha = (source_manifest_sha256(manifest)
                    if isinstance(manifest, dict) else None)
    contrasts = {arm: _empty_contrast(arm, cfg) for arm in DEPTH_ARMS}
    return {
        "schema_version": 1,
        "harness": EXPECTED_HARNESS,
        "round": EXPECTED_ROUND,
        "name": cfg.get("name") if isinstance(cfg, dict) else None,
        "seeds": (list(cfg.get("seeds"))
                  if isinstance(cfg, dict)
                  and isinstance(cfg.get("seeds"), list)
                  else list(EXPECTED_SEEDS)),
        "control_arm": CONTROL_ARM,
        "depth_arms": list(DEPTH_ARMS),
        "arms": list(EXPECTED_ARMS),
        "generated_utc": now_utc(),
        "artifacts_dir": str(artifacts),
        "config_path": str(cfg_path) if cfg_path else None,
        "config_sha256": cfg_sha,
        "config_sha256_lf": cfg_lf,
        "config_canonical_sha256": canon,
        "source_manifest_sha256": manifest_sha,
        "expected_config_sha256_lf": EXPECTED_CONFIG_LF_SHA256,
        "expected_config_canonical_sha256":
            EXPECTED_CONFIG_CANONICAL_SHA256,
        "expected_source_manifest_sha256": EXPECTED_SOURCE_MANIFEST_SHA256,
        "config_validation": {
            "ok": False,
            "problems": list(problems),
            "config_sha256_lf_match": cfg_lf == EXPECTED_CONFIG_LF_SHA256,
            "config_canonical_sha256_match":
                canon == EXPECTED_CONFIG_CANONICAL_SHA256,
            "source_manifest_sha256_match":
                manifest_sha == EXPECTED_SOURCE_MANIFEST_SHA256,
        },
        "gate_rule": _base_gate_rule(cfg if isinstance(cfg, dict) else None),
        "integrity_ok": False,
        "integrity_status": "FAILED",
        "problems": list(problems),
        "extra_artifact_dirs": [],
        "runs": {},
        "per_seed": {},
        "per_seed_deltas": {arm: [] for arm in DEPTH_ARMS},
        "contrasts": contrasts,
        "control_summary": _empty_control_summary(cfg),
        "aggregate": {
            "n_seeds": len(EXPECTED_SEEDS),
            "n_runs_total": EXPECTED_ALL_RUNS_REQUIRED,
            "n_runs_valid": 0,
            "n_seeds_valid": 0,
            "control_arm": CONTROL_ARM,
            "control_mean_eval_loss": None,
            "depth_arm_mean_eval_losses": {arm: None for arm in DEPTH_ARMS},
            "depth_arm_mean_deltas_nats": {arm: None for arm in DEPTH_ARMS},
            "depth_arm_verdicts": {arm: "NO-DATA" for arm in DEPTH_ARMS},
        },
        "overall": {
            "verdict": "NO-DATA",
            "integrity_ok": False,
            "gate_pass": False,
            "overall_winner": None,
            "promoted_arms": [],
            "no_go_arms": [],
            "depth_arm_verdicts": {arm: "NO-DATA" for arm in DEPTH_ARMS},
            "tie_break": None,
            "control_retained": False,
            "conditions": {
                "config_valid": False,
                "all_12_runs_valid": False,
                "all_4_seeds_valid": False,
                "no_extra_artifacts": False,
                "integrity_ok": False,
            },
            "no_data_runs": [],
            "no_claim": DEFAULT_NO_CLAIM,
        },
        "caveats": [
            "Configuration failed validation or could not be loaded; "
            "verdict is fail-closed NO-DATA and never PROMOTED or "
            "CONTROL_RETAINED evidence."],
        "no_claim": DEFAULT_NO_CLAIM,
        "capacity_match": (cfg.get("capacity_match")
                           if isinstance(cfg, dict) else None),
        "expected_tokens": 400031744,
        "workspace": EXPECTED_WORKSPACE,
        "ttl_hours": EXPECTED_TTL_HOURS,
        "seed_scan": (cfg.get("seed_scan")
                      if isinstance(cfg, dict) else None),
    }


def _pre_seed_contrast(seed: int, arm_name: str, by_id: dict) -> dict:
    comp = by_id[run_id_for(CONTROL_ARM, seed)]
    cand = by_id[run_id_for(arm_name, seed)]
    both = bool(comp["valid"] and cand["valid"])
    delta = None
    if both:
        delta = float(cand["eval_loss"]) - float(comp["eval_loss"])
    delta_neg_strict = None
    if delta is not None:
        delta_neg_strict = bool(delta < -NEGATIVE_DELTA_TOLERANCE_NATS)
    return {
        "seed": seed,
        "status": "VALID" if both else "NO-DATA",
        "control_run_id": run_id_for(CONTROL_ARM, seed),
        "candidate_run_id": run_id_for(arm_name, seed),
        "control_eval_loss": comp.get("eval_loss") if both else None,
        "candidate_eval_loss": cand.get("eval_loss") if both else None,
        "delta_nats": delta,
        "delta_lt_zero": (delta is not None and delta < 0.0),
        "delta_strictly_negative": delta_neg_strict,
        "control_wall_seconds": (comp.get("train_wall_seconds")
                                 if both else None),
        "candidate_wall_seconds": (cand.get("train_wall_seconds")
                                   if both else None),
        "control_tok_s": comp.get("tok_s") if both else None,
        "candidate_tok_s": cand.get("tok_s") if both else None,
        "control_peak_memory_mib": (comp.get("peak_memory_mib")
                                    if both else None),
        "candidate_peak_memory_mib": (cand.get("peak_memory_mib")
                                      if both else None),
        "control_peak_gpu_memory_mib": (comp.get("peak_gpu_memory_mib")
                                        if both else None),
        "candidate_peak_gpu_memory_mib": (cand.get("peak_gpu_memory_mib")
                                          if both else None),
        "control_peak_rss_mb": (comp.get("peak_rss_mb")
                                if both else None),
        "candidate_peak_rss_mb": (cand.get("peak_rss_mb")
                                  if both else None),
    }


def _contrast_for(arm_name: str, cfg: dict, seeds: list[int],
                  by_id: dict, per_seed_deltas: dict, integrity_ok: bool,
                  all_runs_valid: bool) -> dict:
    deltas = per_seed_deltas[arm_name]
    valid_deltas = [d for d in deltas if finite_number(d)]
    all_four_valid = (
        len(deltas) == len(seeds) == 4
        and len(valid_deltas) == len(seeds))
    mean_delta = (_mean([float(d) for d in valid_deltas])
                  if valid_deltas else None)
    sd_delta = (statistics.stdev([float(d) for d in valid_deltas])
                if len(valid_deltas) >= 2 else None)
    min_delta = min(valid_deltas) if valid_deltas else None
    max_delta = max(valid_deltas) if valid_deltas else None
    dz = None
    if (mean_delta is not None and sd_delta is not None
            and sd_delta > 0 and math.isfinite(sd_delta)):
        dz = mean_delta / sd_delta
    all_negative = bool(
        all_four_valid
        and all(float(d) < -NEGATIVE_DELTA_TOLERANCE_NATS
                for d in valid_deltas))
    mean_lte = bool(
        all_four_valid and mean_delta is not None
        and mean_delta <= MEAN_DELTA_THRESHOLD_NATS
        + THRESHOLD_FLOAT_TOLERANCE_NATS)
    if not integrity_ok or not all_four_valid:
        verdict = "NO-DATA"
    elif all_negative and mean_lte:
        verdict = "PROMOTED"
    else:
        verdict = "NO-GO"
    promoted = verdict == "PROMOTED"
    cand_recs = [by_id[run_id_for(arm_name, s)] for s in seeds]
    comp_recs = [by_id[run_id_for(CONTROL_ARM, s)] for s in seeds]
    val_cand = [r for r in cand_recs if r["valid"]]
    val_comp = [r for r in comp_recs if r["valid"]]
    mean_cand_loss = _mean([r.get("eval_loss") for r in val_cand]) \
        if len(val_cand) == len(seeds) else None
    mean_comp_loss = _mean([r.get("eval_loss") for r in val_comp]) \
        if len(val_comp) == len(seeds) else None
    mean_cand_bpb = _mean([r.get("bpb") for r in val_cand]) \
        if len(val_cand) == len(seeds) else None
    mean_comp_bpb = _mean([r.get("bpb") for r in val_comp]) \
        if len(val_comp) == len(seeds) else None
    mean_cand_ppl = _mean([r.get("ppl") for r in val_cand]) \
        if len(val_cand) == len(seeds) else None
    mean_comp_ppl = _mean([r.get("ppl") for r in val_comp]) \
        if len(val_comp) == len(seeds) else None
    mean_cand_wall = _mean([r.get("train_wall_seconds") for r in val_cand]) \
        if len(val_cand) == len(seeds) else None
    mean_comp_wall = _mean([r.get("train_wall_seconds") for r in val_comp]) \
        if len(val_comp) == len(seeds) else None
    mean_cand_tok_s = _mean([r.get("tok_s") for r in val_cand]) \
        if len(val_cand) == len(seeds) else None
    mean_comp_tok_s = _mean([r.get("tok_s") for r in val_comp]) \
        if len(val_comp) == len(seeds) else None
    mean_cand_peak = _mean([r.get("peak_memory_mib") for r in val_cand]) \
        if len(val_cand) == len(seeds) else None
    mean_comp_peak = _mean([r.get("peak_memory_mib") for r in val_comp]) \
        if len(val_comp) == len(seeds) else None
    mean_cand_gpu = _mean([r.get("peak_gpu_memory_mib") for r in val_cand]) \
        if len(val_cand) == len(seeds) else None
    mean_comp_gpu = _mean([r.get("peak_gpu_memory_mib") for r in val_comp]) \
        if len(val_comp) == len(seeds) else None
    mean_cand_rss = _mean([r.get("peak_rss_mb") for r in val_cand]) \
        if len(val_cand) == len(seeds) else None
    mean_comp_rss = _mean([r.get("peak_rss_mb") for r in val_comp]) \
        if len(val_comp) == len(seeds) else None
    mean_bpb_delta = (mean_cand_bpb - mean_comp_bpb
                      if mean_cand_bpb is not None
                      and mean_comp_bpb is not None else None)
    mean_rel_delta_pct = None
    if mean_delta is not None and mean_comp_loss is not None \
            and mean_comp_loss > 0:
        mean_rel_delta_pct = 100.0 * mean_delta / mean_comp_loss
    arm_cfg = cfg["arms"][arm_name]
    per_seed = {str(s): _pre_seed_contrast(s, arm_name, by_id)
                for s in seeds}
    conditions = {
        "integrity_ok": bool(integrity_ok),
        "all_runs_valid": bool(all_runs_valid),
        "all_four_seeds_valid": bool(all_four_valid),
        "all_per_seed_deltas_strictly_negative": bool(all_negative),
        "mean_delta_lte_threshold": bool(mean_lte),
    }
    return {
        "arm": arm_name,
        "role": arm_cfg.get("role"),
        "model": arm_cfg.get("model"),
        "params": arm_cfg.get("expected_params"),
        "params_expected": arm_cfg.get("expected_params"),
        "verdict": verdict,
        "decision": verdict,
        "status": verdict,
        "promoted": bool(promoted),
        "no_go": verdict == "NO-GO",
        "gate_pass": bool(promoted),
        "mean_delta_threshold_nats": MEAN_DELTA_THRESHOLD_NATS,
        "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOLERANCE_NATS,
        "negative_delta_float_tolerance_nats":
            NEGATIVE_DELTA_TOLERANCE_NATS,
        "per_seed_deltas_nats": deltas,
        "per_seed": per_seed,
        "n_seeds_valid": len(valid_deltas),
        "mean_delta_nats": mean_delta,
        "sd_delta_nats": sd_delta,
        "sd_method": "sample standard deviation (ddof=1)",
        "paired_effect_size_dz": dz,
        "dz": dz,
        "paired_effect_size_note": (
            "Cohen's dz = mean(delta)/sample_sd(delta); None if sd == 0 or "
            "fewer than 2 deltas"),
        "min_delta_nats": min_delta,
        "max_delta_nats": max_delta,
        "mean_delta_percent_of_mean_control": mean_rel_delta_pct,
        "conditions": conditions,
        "mean_control_eval_loss": mean_comp_loss,
        "mean_candidate_eval_loss": mean_cand_loss,
        "mean_delta_bpb": mean_bpb_delta,
        "mean_control_bpb": mean_comp_bpb,
        "mean_candidate_bpb": mean_cand_bpb,
        "mean_control_ppl": mean_comp_ppl,
        "mean_candidate_ppl": mean_cand_ppl,
        "mean_control_wall_seconds": mean_comp_wall,
        "mean_candidate_wall_seconds": mean_cand_wall,
        "mean_wall_ratio_candidate_over_control": _ratio(
            mean_cand_wall, mean_comp_wall),
        "mean_control_tok_s": mean_comp_tok_s,
        "mean_candidate_tok_s": mean_cand_tok_s,
        "mean_tok_s_ratio_candidate_over_control": _ratio(
            mean_cand_tok_s, mean_comp_tok_s),
        "mean_control_peak_memory_mib": mean_comp_peak,
        "mean_candidate_peak_memory_mib": mean_cand_peak,
        "mean_peak_memory_ratio_candidate_over_control": _ratio(
            mean_cand_peak, mean_comp_peak),
        "mean_control_peak_gpu_memory_mib": mean_comp_gpu,
        "mean_candidate_peak_gpu_memory_mib": mean_cand_gpu,
        "mean_control_peak_rss_mb": mean_comp_rss,
        "mean_candidate_peak_rss_mb": mean_cand_rss,
        "descriptive_context": {
            "gate_inputs": False,
            "note": ("Wall time, tok/s and peak memory are descriptive "
                     "context only (except the pre-registered tie-break "
                     "when both depth arms PROMOTE within 0.005 nats)."),
            "mean_control_wall_seconds": mean_comp_wall,
            "mean_candidate_wall_seconds": mean_cand_wall,
            "mean_wall_ratio_candidate_over_control": _ratio(
                mean_cand_wall, mean_comp_wall),
            "mean_control_tok_s": mean_comp_tok_s,
            "mean_candidate_tok_s": mean_cand_tok_s,
            "mean_tok_s_ratio_candidate_over_control": _ratio(
                mean_cand_tok_s, mean_comp_tok_s),
            "mean_control_peak_memory_mib": mean_comp_peak,
            "mean_candidate_peak_memory_mib": mean_cand_peak,
            "mean_peak_memory_ratio_candidate_over_control": _ratio(
                mean_cand_peak, mean_comp_peak),
        },
    }


def _control_summary(cfg: dict, seeds: list[int], by_id: dict) -> dict:
    recs = [by_id[run_id_for(CONTROL_ARM, s)] for s in seeds]
    valid = [r for r in recs if r["valid"]]
    complete = len(valid) == len(seeds)
    per_seed = {}
    for s in seeds:
        r = by_id[run_id_for(CONTROL_ARM, s)]
        per_seed[str(s)] = {
            "seed": s,
            "run_id": r["run_id"],
            "valid": bool(r["valid"]),
            "status": r["status"],
            "eval_loss": r.get("eval_loss"),
            "ppl": r.get("ppl"),
            "bpb": r.get("bpb"),
            "params": r.get("params"),
            "train_wall_seconds": r.get("train_wall_seconds"),
            "tok_s": r.get("tok_s"),
            "peak_memory_mib": r.get("peak_memory_mib"),
            "peak_gpu_memory_mib": r.get("peak_gpu_memory_mib"),
            "peak_rss_mb": r.get("peak_rss_mb"),
        }
    arm_cfg = cfg["arms"][CONTROL_ARM]
    return {
        "arm": CONTROL_ARM,
        "model": arm_cfg.get("model"),
        "params": arm_cfg.get("expected_params"),
        "params_expected": arm_cfg.get("expected_params"),
        "mean_eval_loss_nats": _mean(
            [r.get("eval_loss") for r in valid]) if complete else None,
        "mean_bpb": _mean([r.get("bpb") for r in valid]) if complete else None,
        "mean_ppl": _mean([r.get("ppl") for r in valid]) if complete else None,
        "mean_wall_seconds": (_mean(
            [r.get("train_wall_seconds") for r in valid])
            if complete else None),
        "mean_tok_s": (_mean([r.get("tok_s") for r in valid])
                       if complete else None),
        "mean_peak_memory_mib": (_mean(
            [r.get("peak_memory_mib") for r in valid])
            if complete else None),
        "mean_peak_gpu_memory_mib": (_mean(
            [r.get("peak_gpu_memory_mib") for r in valid])
            if complete else None),
        "mean_peak_rss_mb": (_mean([r.get("peak_rss_mb") for r in valid])
                             if complete else None),
        "n_seeds_valid": len(valid),
        "per_seed": per_seed,
    }


def _compute_tie_break(cfg: dict, contrasts: dict,
                       by_id: dict, seeds: list[int]) -> dict:
    """Apply the frozen tie-break when both depth arms are PROMOTED."""
    arms = list(DEPTH_ARMS)
    means = {a: contrasts[a]["mean_candidate_eval_loss"] for a in arms}
    weights = {a: len(seeds) for a in arms}
    walls = {}
    params = {a: int(cfg["arms"][a]["expected_params"]) for a in arms}
    for a in arms:
        walls[a] = _mean([by_id[run_id_for(a, s)].get("train_wall_seconds")
                          for s in seeds])
    diff = abs(float(means[arms[0]]) - float(means[arms[1]]))
    info = {
        "rule": cfg["decision"]["tie_break_rule"],
        "max_mean_loss_diff_nats": TIE_BREAK_MAX_DIFF,
        "mean_eval_losses": dict(means),
        "mean_loss_diff_nats": diff,
        "mean_wall_seconds": dict(walls),
        "expected_params": dict(params),
        "threshold_tie_break_used": bool(diff <= TIE_BREAK_MAX_DIFF),
        "stage": None,
        "winner": None,
    }
    if diff > TIE_BREAK_MAX_DIFF:
        # Step (1): lower mean eval loss wins outright.
        if means[arms[0]] < means[arms[1]]:
            winner = arms[0]
        elif means[arms[1]] < means[arms[0]]:
            winner = arms[1]
        else:
            # Exact equality cannot have diff > 0.005; defensive only.
            winner = arms[0]
        info["stage"] = "lower_mean_eval_loss"
        info["winner"] = winner
        return info
    # Step (2): within 0.005 nats -> lower mean wall-clock mean.
    if walls[arms[0]] is not None and walls[arms[1]] is not None \
            and walls[arms[0]] != walls[arms[1]]:
        winner = (arms[0] if walls[arms[0]] < walls[arms[1]]
                  else arms[1])
        info["stage"] = "lower_mean_wall_seconds"
        info["winner"] = winner
        return info
    # Step (3): equal mean wall-clock -> lower expected params.
    if params[arms[0]] != params[arms[1]]:
        winner = (arms[0] if params[arms[0]] < params[arms[1]]
                  else arms[1])
        info["stage"] = "lower_expected_params"
        info["winner"] = winner
        return info
    # Step (4): frozen depth-arm order (12l640 before 6l896).
    info["stage"] = "frozen_depth_arm_order"
    info["winner"] = arms[0]
    return info


def aggregate(artifacts_dir: str | Path,
              config_path: str | Path | None = None
              ) -> tuple[dict, list[str]]:
    """Aggregate screen artifacts and return ``(summary, problems)``.

    ``problems`` is empty iff the frozen config is valid, all 12 runs are VALID
    and there are no extra/missing/corrupt/invalid run artifacts. Integrity
    failures produce verdict ``NO-DATA`` (never PROMOTED/CONTROL_RETAINED).
    """
    artifacts = Path(artifacts_dir)
    cfg_path = Path(config_path) if config_path is not None else None
    problems: list[str] = []
    raw_bytes = None
    cfg_err = None
    if cfg_path is None:
        cfg_err = "config not found"
        cfg = None
    elif not cfg_path.is_file():
        cfg_err = f"config not found: {cfg_path}"
        cfg = None
    else:
        try:
            raw_bytes = cfg_path.read_bytes()
            cfg = json.loads(raw_bytes.decode("utf-8"))
            if not isinstance(cfg, dict):
                cfg_err = f"config {cfg_path} is not a JSON object"
                cfg = None
        except Exception as exc:  # noqa: BLE001
            cfg_err = f"cannot read config {cfg_path}: {exc!r}"
            cfg = None
    cfg_validation_problems: list[str] = []
    if cfg_err:
        problems.append(cfg_err)
    elif cfg is not None:
        cfg_validation_problems = validate_config(cfg)
        cfg_validation_problems.extend(
            p for p in frozen_config_problems(cfg, raw_bytes)
            if p not in cfg_validation_problems)
        problems.extend(cfg_validation_problems)
    config_ok = (not cfg_err and not cfg_validation_problems
                 and isinstance(cfg, dict))
    if not config_ok:
        return _invalid_config_summary(
            cfg, cfg_path, artifacts,
            ([cfg_err] if cfg_err else []) + cfg_validation_problems,
            raw_bytes=raw_bytes), problems

    if not artifacts.is_dir():
        problems.append(f"artifacts directory not found: {artifacts}")

    assert raw_bytes is not None and cfg_path is not None
    cfg_sha_raw = sha256_file(cfg_path)
    cfg_sha_lf = lf_normalized_sha256(raw_bytes)
    cfg_sha_canon = config_canonical_sha256(cfg)
    manifest_sha = source_manifest_sha256(cfg["source_manifest"])
    frozen_sha_ok = (
        cfg_sha_lf == EXPECTED_CONFIG_LF_SHA256
        and cfg_sha_canon == EXPECTED_CONFIG_CANONICAL_SHA256
        and manifest_sha == EXPECTED_SOURCE_MANIFEST_SHA256)
    if not frozen_sha_ok:
        problems.append("frozen config/manifest SHA-256 mismatch")

    decision = cfg["decision"]
    no_claim = str(decision["no_claim"])
    seeds = [int(s) for s in cfg["seeds"]]
    tokens = expected_tokens(cfg)
    baseline_params = int(cfg["capacity_match"]["baseline_params"])
    tolerance_pct = float(cfg["capacity_match"]["tolerance_pct"])
    control_params = int(cfg["arms"][CONTROL_ARM]["expected_params"])
    expected_order = expected_run_order_from_cfg(cfg)
    expected_ids = [run_id_for(arm_name, seed)
                    for arm_name, seed in expected_order]

    runs_out: dict[str, dict] = {}
    run_records: list[dict] = []
    for arm_name, seed in expected_order:
        run_id = run_id_for(arm_name, seed)
        rec = validate_run_artifacts(cfg, arm_name, seed,
                                     artifacts / run_id)
        run_records.append(rec)
        problems.extend(rec["problems"])
        eval_entry = rec.get("eval_entry")
        run_obj = rec.get("run")
        runs_out[run_id] = {
            "run_id": run_id,
            "arm": arm_name,
            "seed": seed,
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
            "optimizer_name": ((run_obj or {}).get("optimizer_name")
                               if isinstance(run_obj, dict) else None),
            "optimizer_config": ((run_obj or {}).get("optimizer_config")
                                 if isinstance(run_obj, dict) else None),
            "corpus_sha256": rec.get("corpus_sha256"),
            "run_json_sha256": rec.get("run_json_sha256"),
            "eval_json_sha256": rec.get("eval_json_sha256"),
            "eval": eval_entry,
            "run": run_obj,
        }

    # Fail-closed extra/duplicate artifact detection: any unexpected directory
    # under artifacts/ (wrong arm, wrong seed, duplicate copy) invalidates all.
    extra_dirs: list[str] = []
    if artifacts.is_dir():
        known = set(expected_ids)
        for child in sorted(artifacts.iterdir()):
            if child.is_dir() and child.name not in known:
                extra_dirs.append(child.name)
                problems.append(
                    f"unexpected extra artifact directory: {child.name}")
    by_id = {rec["run_id"]: rec for rec in run_records}
    all_runs_valid = (
        len(run_records) == EXPECTED_ALL_RUNS_REQUIRED
        and all(rec["valid"] for rec in run_records))
    no_extra_artifacts = not extra_dirs
    integrity_ok = bool(not problems and frozen_sha_ok and all_runs_valid
                        and no_extra_artifacts)

    seeds_out: dict[str, dict] = {}
    per_seed_deltas_by_arm: dict[str, list[float | None]] = {
        arm: [] for arm in DEPTH_ARMS}
    for seed in seeds:
        control_id = run_id_for(CONTROL_ARM, seed)
        base = by_id[control_id]
        base_valid = bool(base["valid"])
        depth_out: dict[str, dict] = {}
        seed_runs_valid = 1 if base_valid else 0
        all_three_valid = base_valid
        for arm_name in DEPTH_ARMS:
            cand_id = run_id_for(arm_name, seed)
            cand = by_id[cand_id]
            cand_valid = bool(cand["valid"])
            both_valid = bool(base_valid and cand_valid)
            delta = None
            if both_valid:
                delta = float(cand["eval_loss"]) - float(base["eval_loss"])
            per_seed_deltas_by_arm[arm_name].append(delta)
            if cand_valid:
                seed_runs_valid += 1
            else:
                all_three_valid = False
            depth_out[arm_name] = {
                "run_id": cand_id,
                "arm": arm_name,
                "valid": cand_valid,
                "status": "VALID" if cand_valid else "NO-DATA",
                "eval_loss": (cand.get("eval_loss") if both_valid else None),
                "candidate_eval_loss": (
                    cand.get("eval_loss") if both_valid else None),
                "control_eval_loss": (
                    base.get("eval_loss") if both_valid else None),
                "delta_candidate_minus_control_nats": delta,
                "delta_nats": delta,
                "delta_strictly_negative": (
                    (delta < -NEGATIVE_DELTA_TOLERANCE_NATS)
                    if delta is not None else None),
                "params": cand.get("params"),
                "params_expected": cand.get("params_expected"),
                "params_match": cand.get("params_match"),
                "train_wall_seconds": cand.get("train_wall_seconds"),
                "tok_s": cand.get("tok_s"),
                "peak_memory_mib": cand.get("peak_memory_mib"),
                "peak_gpu_memory_mib": cand.get("peak_gpu_memory_mib"),
                "peak_rss_mb": cand.get("peak_rss_mb"),
            }
        seeds_out[str(seed)] = {
            "seed": seed,
            "status": "VALID" if all_three_valid else "NO-DATA",
            "all_three_arms_valid": all_three_valid,
            "runs_valid": seed_runs_valid,
            "control_arm": CONTROL_ARM,
            "control_run_id": control_id,
            "control_valid": base_valid,
            "control_status": "VALID" if base_valid else "NO-DATA",
            "control_eval_loss": (
                base.get("eval_loss") if base_valid else None),
            "control_params": base.get("params"),
            "control": {
                "run_id": control_id,
                "valid": base_valid,
                "status": "VALID" if base_valid else "NO-DATA",
                "eval_loss": (base.get("eval_loss") if base_valid else None),
                "params": base.get("params"),
                "train_wall_seconds": base.get("train_wall_seconds"),
                "tok_s": base.get("tok_s"),
                "peak_memory_mib": base.get("peak_memory_mib"),
                "peak_gpu_memory_mib": base.get("peak_gpu_memory_mib"),
                "peak_rss_mb": base.get("peak_rss_mb"),
            },
            "depth_arms": depth_out,
        }

    contrasts = {
        arm: _contrast_for(arm, cfg, seeds, by_id,
                           per_seed_deltas_by_arm, integrity_ok,
                           all_runs_valid)
        for arm in DEPTH_ARMS
    }
    control_summary = _control_summary(cfg, seeds, by_id)

    n_runs_valid = sum(1 for rec in run_records if rec["valid"])
    n_seeds_valid = sum(
        1 for seed in seeds
        if all(by_id[run_id_for(a, seed)]["valid"] for a in EXPECTED_ARMS))
    promoted_arms = [arm for arm in DEPTH_ARMS
                     if contrasts[arm]["verdict"] == "PROMOTED"]
    no_go_arms = [arm for arm in DEPTH_ARMS
                  if contrasts[arm]["verdict"] == "NO-GO"]
    no_data_arms = [arm for arm in DEPTH_ARMS
                    if contrasts[arm]["verdict"] == "NO-DATA"]

    tie_break = None
    if not integrity_ok:
        verdict = "NO-DATA"
        overall_winner = None
        gate_pass = False
        control_retained = False
    elif len(promoted_arms) == 0:
        verdict = "CONTROL_RETAINED"
        overall_winner = CONTROL_ARM
        gate_pass = False
        control_retained = True
    elif len(promoted_arms) == 1:
        verdict = "PROMOTED"
        overall_winner = promoted_arms[0]
        gate_pass = True
        control_retained = False
    else:
        tie_break = _compute_tie_break(cfg, contrasts, by_id, seeds)
        verdict = "PROMOTED"
        overall_winner = tie_break["winner"]
        gate_pass = True
        control_retained = False

    aggregate_arms = {}
    for arm in EXPECTED_ARMS:
        recs = [by_id[run_id_for(arm, s)] for s in seeds]
        valid = [r for r in recs if r["valid"]]
        complete = len(valid) == len(seeds)
        if arm == CONTROL_ARM:
            aggregate_arms[arm] = {
                "role": "control",
                "expected_params": EXPECTED_PARAMS[arm],
                "mean_eval_loss_nats": control_summary["mean_eval_loss_nats"],
                "mean_bpb": control_summary["mean_bpb"],
                "mean_ppl": control_summary["mean_ppl"],
                "mean_wall_seconds": control_summary["mean_wall_seconds"],
                "mean_tok_s": control_summary["mean_tok_s"],
                "mean_peak_memory_mib":
                    control_summary["mean_peak_memory_mib"],
                "mean_peak_gpu_memory_mib":
                    control_summary["mean_peak_gpu_memory_mib"],
                "mean_peak_rss_mb": control_summary["mean_peak_rss_mb"],
                "verdict": None,
            }
        else:
            c = contrasts[arm]
            aggregate_arms[arm] = {
                "role": "depth_candidate",
                "expected_params": EXPECTED_PARAMS[arm],
                "mean_eval_loss_nats": c["mean_candidate_eval_loss"],
                "mean_bpb": c["mean_candidate_bpb"],
                "mean_ppl": c["mean_candidate_ppl"],
                "mean_wall_seconds": c["mean_candidate_wall_seconds"],
                "mean_tok_s": c["mean_candidate_tok_s"],
                "mean_peak_memory_mib": c["mean_candidate_peak_memory_mib"],
                "mean_peak_gpu_memory_mib":
                    c["mean_candidate_peak_gpu_memory_mib"],
                "mean_peak_rss_mb": c["mean_candidate_peak_rss_mb"],
                "verdict": c["verdict"],
            }
        del complete

    aggregate_out = {
        "n_seeds": len(seeds),
        "n_runs_total": len(run_records),
        "n_runs_valid": n_runs_valid,
        "n_seeds_valid": n_seeds_valid,
        "control_arm": CONTROL_ARM,
        "control_mean_eval_loss": control_summary["mean_eval_loss_nats"],
        "depth_arm_mean_eval_losses": {
            arm: contrasts[arm]["mean_candidate_eval_loss"]
            for arm in DEPTH_ARMS},
        "depth_arm_mean_deltas_nats": {
            arm: contrasts[arm]["mean_delta_nats"] for arm in DEPTH_ARMS},
        "depth_arm_verdicts": {
            arm: contrasts[arm]["verdict"] for arm in DEPTH_ARMS},
        "capacity_params": {
            arm: int(cfg["arms"][arm]["expected_params"])
            for arm in EXPECTED_ARMS},
        "paired_delta_params_vs_control": {
            arm: int(cfg["arms"][arm]["expected_params"]) - control_params
            for arm in DEPTH_ARMS},
        "baseline_params": baseline_params,
        "tolerance_pct": tolerance_pct,
        "arms": aggregate_arms,
    }

    overall = {
        "verdict": verdict,
        "integrity_ok": bool(integrity_ok),
        "gate_pass": bool(gate_pass),
        "overall_winner": overall_winner,
        "promoted_arms": promoted_arms,
        "no_go_arms": no_go_arms,
        "depth_arm_verdicts": {
            arm: contrasts[arm]["verdict"] for arm in DEPTH_ARMS},
        "no_data_arms": no_data_arms,
        "tie_break": tie_break,
        "control_retained": bool(control_retained),
        "conditions": {
            "config_valid": True,
            "all_12_runs_valid": bool(all_runs_valid),
            "all_4_seeds_valid": bool(n_seeds_valid == len(seeds)),
            "no_extra_artifacts": bool(no_extra_artifacts),
            "integrity_ok": bool(integrity_ok),
        },
        "no_data_runs": [rec["run_id"] for rec in run_records
                         if not rec["valid"]],
        "no_claim": no_claim,
    }

    summary = {
        "schema_version": 1,
        "harness": EXPECTED_HARNESS,
        "round": EXPECTED_ROUND,
        "name": cfg.get("name"),
        "seeds": seeds,
        "control_arm": CONTROL_ARM,
        "depth_arms": list(DEPTH_ARMS),
        "arms": list(EXPECTED_ARMS),
        "generated_utc": now_utc(),
        "artifacts_dir": str(artifacts),
        "config_path": str(cfg_path),
        "config_sha256": cfg_sha_raw,
        "config_sha256_lf": cfg_sha_lf,
        "config_canonical_sha256": cfg_sha_canon,
        "source_manifest_sha256": manifest_sha,
        "expected_config_sha256_lf": EXPECTED_CONFIG_LF_SHA256,
        "expected_config_canonical_sha256":
            EXPECTED_CONFIG_CANONICAL_SHA256,
        "expected_source_manifest_sha256": EXPECTED_SOURCE_MANIFEST_SHA256,
        "config_validation": {
            "ok": True,
            "problems": [],
            "config_sha256_lf_match":
                cfg_sha_lf == EXPECTED_CONFIG_LF_SHA256,
            "config_canonical_sha256_match":
                cfg_sha_canon == EXPECTED_CONFIG_CANONICAL_SHA256,
            "source_manifest_sha256_match":
                manifest_sha == EXPECTED_SOURCE_MANIFEST_SHA256,
        },
        "gate_rule": _base_gate_rule(cfg),
        "integrity_ok": bool(integrity_ok),
        "integrity_status": "VALID" if integrity_ok else "FAILED",
        "problems": problems,
        "extra_artifact_dirs": extra_dirs,
        "runs": runs_out,
        "per_seed": seeds_out,
        "per_seed_deltas": per_seed_deltas_by_arm,
        "contrasts": contrasts,
        "control_summary": control_summary,
        "aggregate": aggregate_out,
        "overall": overall,
        "caveats": list(decision.get("caveats", [])),
        "no_claim": no_claim,
        "capacity_match": cfg.get("capacity_match"),
        "source_manifest": cfg.get("source_manifest"),
        "base_commit": cfg.get("base_commit"),
        "expected_tokens": tokens,
        "workspace": EXPECTED_WORKSPACE,
        "ttl_hours": EXPECTED_TTL_HOURS,
        "seed_scan": cfg.get("seed_scan"),
    }
    return summary, problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--artifacts", required=True,
        help="directory containing <arm>_s<seed>/{run.json,eval.json}")
    ap.add_argument("--out", required=True, help="summary JSON output path")
    ap.add_argument("--config", required=True,
                    help="frozen screen config JSON")
    args = ap.parse_args(argv)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    # Remove any stale summary/tmp up front so a timeout/error cannot leave an
    # old verdict at --out; write to a temp file then atomically replace.
    for stale in (out, tmp):
        if stale.exists():
            stale.unlink()
    try:
        summary, problems = aggregate(args.artifacts,
                                      config_path=args.config)
        tmp.write_text(json.dumps(summary, ensure_ascii=True, indent=2,
                                  sort_keys=True) + "\n",
                       encoding="utf-8")
        os.replace(tmp, out)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise
    print(json.dumps({
        "out": str(out),
        "harness": summary.get("harness"),
        "round": summary.get("round"),
        "name": summary.get("name"),
        "control_arm": summary.get("control_arm"),
        "depth_arms": summary.get("depth_arms"),
        "integrity_ok": summary["integrity_ok"],
        "integrity_status": summary.get("integrity_status"),
        "problems": problems,
        "overall": summary["overall"],
        "aggregate": {
            "n_runs_total": summary["aggregate"].get("n_runs_total"),
            "n_runs_valid": summary["aggregate"].get("n_runs_valid"),
            "control_mean_eval_loss":
                summary["aggregate"].get("control_mean_eval_loss"),
            "depth_arm_mean_eval_losses":
                summary["aggregate"].get("depth_arm_mean_eval_losses"),
            "depth_arm_mean_deltas_nats":
                summary["aggregate"].get("depth_arm_mean_deltas_nats"),
            "depth_arm_verdicts":
                summary["aggregate"].get("depth_arm_verdicts"),
        },
        "contrasts": {
            arm: {
                "verdict": rec["verdict"],
                "mean_delta_nats": rec["mean_delta_nats"],
                "sd_delta_nats": rec["sd_delta_nats"],
                "paired_effect_size_dz": rec["paired_effect_size_dz"],
                "per_seed_deltas_nats": rec["per_seed_deltas_nats"],
                "mean_candidate_eval_loss":
                    rec["mean_candidate_eval_loss"],
                "mean_control_eval_loss": rec["mean_control_eval_loss"],
                "conditions": rec["conditions"],
            }
            for arm, rec in summary["contrasts"].items()
        },
    }, indent=2, sort_keys=True))
    return 0 if summary["integrity_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
