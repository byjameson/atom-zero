"""Local aggregation and pre-registered gate for the 3-seed paired confirmation
of the Modern block + Gated DeltaNet stack.

Reads per-run ``artifacts/<arm>_s<seed>/{run.json,eval.json}`` produced by
``research/modern_deltanet_confirmation_runner.py``, validates them fail-closed
against the frozen confirmation config (including the pinned frozen config
SHA-256, source manifest SHA-256, per-run identity/order/CLI/corpus/config/
checkpoint metadata), computes paired per-seed deltas
``modern_deltanet - modern`` and aggregate statistics, and applies the frozen
gate:

  PASS iff all 6 runs are VALID
       AND all 3 per-seed deltas (modern_deltanet - modern) are strictly < 0
       AND mean(delta) <= -0.01 nats.

Otherwise ``FAIL`` when all 6 runs are valid (gate not met), or ``NO-DATA``
when the config or any run is missing/corrupt/schema-invalid (fail-closed;
never PASS).

Exit code convention (same as screen/arch2): 0 when ``integrity_ok`` is true
(valid PASS or valid FAIL), 1 on NO-DATA / config validation failure / any
problem. The summary file is always written atomically (tmp file + replace).

Usage:
  python research/modern_deltanet_confirmation_aggregate.py \
    --artifacts DIR --config CONFIRMATION_CONFIG.json --out SUMMARY.json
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
    from research.modern_deltanet_confirmation_schema import (
        COMPARATOR_ARM,
        EXPECTED_ALL_RUNS_REQUIRED,
        EXPECTED_ARMS,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_HARNESS,
        EXPECTED_MEAN_DELTA_THRESHOLD_NATS,
        EXPECTED_NAME,
        EXPECTED_ROUND,
        EXPECTED_SEEDS,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        EXPECTED_TTL_HOURS,
        EXPECTED_WORKSPACE,
        PRIMARY_CANDIDATE_ARM,
        config_canonical_sha256,
        finite_number,
        frozen_config_problems,
        lf_normalized_sha256,
        load_config_file,
        run_id_for,
        source_manifest_sha256,
        validate_config,
        validate_run_artifacts,
    )
except ImportError:  # pragma: no cover - direct script execution
    from modern_deltanet_confirmation_schema import (  # type: ignore
        COMPARATOR_ARM,
        EXPECTED_ALL_RUNS_REQUIRED,
        EXPECTED_ARMS,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_HARNESS,
        EXPECTED_MEAN_DELTA_THRESHOLD_NATS,
        EXPECTED_NAME,
        EXPECTED_ROUND,
        EXPECTED_SEEDS,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        EXPECTED_TTL_HOURS,
        EXPECTED_WORKSPACE,
        PRIMARY_CANDIDATE_ARM,
        config_canonical_sha256,
        finite_number,
        frozen_config_problems,
        lf_normalized_sha256,
        load_config_file,
        run_id_for,
        source_manifest_sha256,
        validate_config,
        validate_run_artifacts,
    )

# Float-representation tolerance only (1e-12 nats, far below the 0.01 gate):
# ensures an exact -0.01 boundary mean passes despite loss subtraction
# rounding.
THRESHOLD_FLOAT_TOL = 1e-12
DEFAULT_NO_CLAIM = (
    "Pre-registered 3-seed paired confirmation only: a PASS confirms the "
    "combined modern_deltanet stack over the paired modern comparator at the "
    "frozen 400M-token recipe. It is not a release, capability, ASI/RSI or "
    "Terminal-Bench claim."
)
RULE_TEXT = (
    "PASS iff all 6 runs are VALID AND all 3 per-seed deltas "
    "(modern_deltanet - modern) are strictly < 0 AND mean(delta) <= -0.01 "
    "nats"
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


def _invalid_config_summary(cfg, cfg_path, artifacts, problems,
                            raw_bytes=None):
    cfg_sha = (sha256_file(cfg_path)
               if cfg_path and cfg_path.is_file() else None)
    cfg_lf = (lf_normalized_sha256(raw_bytes)
              if raw_bytes is not None else None)
    canon = (config_canonical_sha256(cfg)
             if isinstance(cfg, dict) else None)
    manifest = cfg.get("source_manifest") if isinstance(cfg, dict) else None
    manifest_sha = (source_manifest_sha256(manifest)
                    if isinstance(manifest, dict) else None)
    return {
        "schema_version": 1,
        "harness": EXPECTED_HARNESS,
        "name": cfg.get("name") if isinstance(cfg, dict) else None,
        "round": cfg.get("round") if isinstance(cfg, dict) else None,
        "seeds": (list(cfg.get("seeds"))
                  if isinstance(cfg, dict)
                  and isinstance(cfg.get("seeds"), list) else None),
        "comparator_arm": COMPARATOR_ARM,
        "candidate_arm": PRIMARY_CANDIDATE_ARM,
        "primary_candidate_arm": PRIMARY_CANDIDATE_ARM,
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
        "gate_rule": {
            "all_runs_required": EXPECTED_ALL_RUNS_REQUIRED,
            "require_all_per_seed_deltas_negative": True,
            "mean_delta_threshold_nats":
                EXPECTED_MEAN_DELTA_THRESHOLD_NATS,
            "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOL,
            "rule": RULE_TEXT,
        },
        "integrity_ok": False,
        "problems": list(problems),
        "runs": {},
        "per_seed": {},
        "per_seed_deltas": [],
        "aggregate": {
            "n_seeds": len(EXPECTED_SEEDS),
            "n_runs_total": EXPECTED_ALL_RUNS_REQUIRED,
            "n_runs_valid": 0,
            "n_seeds_valid": 0,
            "per_seed_deltas_nats": [],
            "mean_delta_nats": None,
            "sd_delta_nats": None,
            "min_delta_nats": None,
            "max_delta_nats": None,
            "all_deltas_negative": False,
            "mean_delta_lte_threshold": False,
            "paired_effect_size_dz": None,
            "gate_pass": False,
        },
        "overall": {
            "verdict": "NO-DATA",
            "gate_pass": False,
            "conditions": {
                "config_valid": False,
                "all_6_runs_valid": False,
                "all_3_per_seed_deltas_negative": False,
                "mean_delta_lte_minus_0_01": False,
            },
            "no_data_runs": [],
            "no_claim": DEFAULT_NO_CLAIM,
        },
        "caveats": [
            "Configuration failed validation or could not be loaded; "
            "verdict is fail-closed NO-DATA."
        ],
        "no_claim": DEFAULT_NO_CLAIM,
        "expected_tokens": 400031744,
    }


def aggregate(artifacts_dir: str | Path,
              config_path: str | Path | None = None
              ) -> tuple[dict, list[str]]:
    """Aggregate confirmation artifacts and return ``(summary, problems)``.

    ``problems`` is empty iff the frozen config is valid and all 6 runs are
    VALID. Missing/corrupt/invalid runs still produce a summary with verdict
    ``NO-DATA``; the gate never PASSes on partial or invalid data.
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
    threshold = float(decision["mean_delta_threshold_nats"])
    no_claim = str(decision["no_claim"])
    seeds = [int(s) for s in cfg["seeds"]]
    tokens = (int(cfg["recipe"]["steps"]) * int(cfg["recipe"]["batch"])
              * int(cfg["recipe"]["grad_accum"])
              * int(cfg["recipe"]["seq"]))
    baseline_params = int(cfg["capacity_match"]["baseline_params"])
    tolerance_pct = float(cfg["capacity_match"]["tolerance_pct"])
    comparator_params = int(cfg["arms"][COMPARATOR_ARM]["expected_params"])
    candidate_params = int(cfg["arms"][PRIMARY_CANDIDATE_ARM]["expected_params"])
    expected_order = expected_run_order_from_cfg(cfg)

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
            "corpus_sha256": rec.get("corpus_sha256"),
            "eval": eval_entry,
            "run": run_obj,
        }

    by_id = {rec["run_id"]: rec for rec in run_records}
    seeds_out: dict[str, dict] = {}
    per_seed_deltas: list[float | None] = []
    for seed in seeds:
        base_id = run_id_for(COMPARATOR_ARM, seed)
        cand_id = run_id_for(PRIMARY_CANDIDATE_ARM, seed)
        base = by_id[base_id]
        cand = by_id[cand_id]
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
            if finite_number(base.get("bpb")) \
                    and finite_number(cand.get("bpb")):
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
            "comparator_run_id": base_id,
            "candidate_run_id": cand_id,
            "comparator_arm": COMPARATOR_ARM,
            "candidate_arm": PRIMARY_CANDIDATE_ARM,
            "baseline_eval_loss": (
                base.get("eval_loss") if both_valid else None),
            "comparator_eval_loss": (
                base.get("eval_loss") if both_valid else None),
            "candidate_eval_loss": (
                cand.get("eval_loss") if both_valid else None),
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
                COMPARATOR_ARM: base.get("params"),
                PRIMARY_CANDIDATE_ARM: cand.get("params"),
            },
        }

    all_valid = (len(run_records) == EXPECTED_ALL_RUNS_REQUIRED
                 and all(rec["valid"] for rec in run_records))
    valid_deltas = [d for d in per_seed_deltas if finite_number(d)]
    n_valid_seeds = len(valid_deltas)
    mean_delta = _mean(valid_deltas) if valid_deltas else None
    sd_delta = (statistics.stdev([float(d) for d in valid_deltas])
                if len(valid_deltas) >= 2 else None)
    min_delta = min(valid_deltas) if valid_deltas else None
    max_delta = max(valid_deltas) if valid_deltas else None
    dz = None
    if (mean_delta is not None and sd_delta is not None
            and sd_delta > 0 and math.isfinite(sd_delta)):
        dz = mean_delta / sd_delta

    all_deltas_negative = (
        all_valid and len(valid_deltas) == len(seeds)
        and all(float(d) < 0.0 for d in valid_deltas))
    mean_lte_threshold = (
        all_valid and len(valid_deltas) == len(seeds)
        and mean_delta is not None
        and mean_delta <= threshold + THRESHOLD_FLOAT_TOL)
    gate_pass = bool(all_valid and all_deltas_negative
                     and mean_lte_threshold)
    verdict = ("PASS" if gate_pass else "FAIL") if all_valid else "NO-DATA"
    no_data_runs = [rec["run_id"] for rec in run_records
                    if not rec["valid"]]

    base_recs = [by_id[run_id_for(COMPARATOR_ARM, s)] for s in seeds]
    cand_recs = [by_id[run_id_for(PRIMARY_CANDIDATE_ARM, s)] for s in seeds]
    mean_base_loss = _mean([r.get("eval_loss") for r in base_recs
                            if r["valid"]])
    mean_cand_loss = _mean([r.get("eval_loss") for r in cand_recs
                            if r["valid"]])
    mean_base_bpb = _mean([r.get("bpb") for r in base_recs if r["valid"]])
    mean_cand_bpb = _mean([r.get("bpb") for r in cand_recs if r["valid"]])
    mean_base_ppl = _mean([r.get("ppl") for r in base_recs if r["valid"]])
    mean_cand_ppl = _mean([r.get("ppl") for r in cand_recs if r["valid"]])
    mean_base_wall = _mean([r.get("train_wall_seconds") for r in base_recs
                            if r["valid"]])
    mean_cand_wall = _mean([r.get("train_wall_seconds") for r in cand_recs
                            if r["valid"]])
    mean_base_tok_s = _mean([r.get("tok_s") for r in base_recs
                             if r["valid"]])
    mean_cand_tok_s = _mean([r.get("tok_s") for r in cand_recs if r["valid"]])
    mean_base_peak = _mean([r.get("peak_memory_mib") for r in base_recs
                            if r["valid"]])
    mean_cand_peak = _mean([r.get("peak_memory_mib") for r in cand_recs
                            if r["valid"]])
    mean_bpb_delta = None
    if mean_base_bpb is not None and mean_cand_bpb is not None:
        mean_bpb_delta = mean_cand_bpb - mean_base_bpb
    mean_rel_delta_pct = None
    if mean_delta is not None and mean_base_loss is not None \
            and mean_base_loss > 0:
        mean_rel_delta_pct = 100.0 * mean_delta / mean_base_loss

    delta_params = candidate_params - comparator_params
    delta_params_pct = (100.0 * delta_params / comparator_params
                        if comparator_params > 0 else None)
    comparator_delta_dense = comparator_params - baseline_params
    candidate_delta_dense = candidate_params - baseline_params
    capacity_out = {
        "baseline_params": baseline_params,
        "comparator_arm": COMPARATOR_ARM,
        "candidate_arm": PRIMARY_CANDIDATE_ARM,
        "comparator_params": comparator_params,
        "candidate_params": candidate_params,
        "comparator_delta_vs_dense_params":
            comparator_delta_dense,
        "comparator_delta_vs_dense_pct": (
            100.0 * comparator_delta_dense / baseline_params
            if baseline_params > 0 else None),
        "candidate_delta_vs_dense_params":
            candidate_delta_dense,
        "candidate_delta_vs_dense_pct": (
            100.0 * candidate_delta_dense / baseline_params
            if baseline_params > 0 else None),
        "paired_delta_params_candidate_minus_comparator": delta_params,
        "paired_delta_pct_vs_comparator": delta_params_pct,
        "tolerance_pct": tolerance_pct,
        "comparator_within_tolerance": (
            abs(100.0 * comparator_delta_dense / baseline_params)
            <= tolerance_pct + 1e-12 if baseline_params > 0 else False),
        "candidate_within_tolerance": (
            abs(100.0 * candidate_delta_dense / baseline_params)
            <= tolerance_pct + 1e-12 if baseline_params > 0 else False),
        "within_tolerance": (
            delta_params_pct is not None
            and abs(delta_params_pct) <= tolerance_pct + 1e-12),
        "all_runs_actual_params_match_expected": all(
            r.get("params") == r.get("params_expected")
            and r.get("capacity_matched") is True for r in run_records),
        "criterion": cfg["capacity_match"]["criterion"],
    }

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
        "comparator_arm": COMPARATOR_ARM,
        "candidate_arm": PRIMARY_CANDIDATE_ARM,
        "candidate_is_primary": PRIMARY_CANDIDATE_ARM,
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
        "mean_wall_ratio_candidate_over_comparator": _ratio(
            mean_cand_wall, mean_base_wall),
        "mean_wall_ratio_candidate_over_baseline": _ratio(
            mean_cand_wall, mean_base_wall),
        "mean_comparator_tok_s": mean_base_tok_s,
        "mean_candidate_tok_s": mean_cand_tok_s,
        "mean_baseline_tok_s": mean_base_tok_s,
        "mean_tok_s_ratio_candidate_over_comparator": _ratio(
            mean_cand_tok_s, mean_base_tok_s),
        "mean_tok_s_ratio_candidate_over_baseline": _ratio(
            mean_cand_tok_s, mean_base_tok_s),
        "mean_comparator_peak_memory_mib": mean_base_peak,
        "mean_candidate_peak_memory_mib": mean_cand_peak,
        "mean_peak_memory_ratio_candidate_over_comparator": _ratio(
            mean_cand_peak, mean_base_peak),
        "params": {
            COMPARATOR_ARM: comparator_params,
            PRIMARY_CANDIDATE_ARM: candidate_params,
        },
        "capacity_match": capacity_out,
        "gate_pass": gate_pass,
    }

    conditions = {
        "config_valid": True,
        "all_6_runs_valid": bool(all_valid),
        "all_3_per_seed_deltas_negative": bool(all_deltas_negative),
        "mean_delta_lte_minus_0_01": bool(mean_lte_threshold),
    }
    summary = {
        "schema_version": 1,
        "harness": EXPECTED_HARNESS,
        "round": EXPECTED_ROUND,
        "name": cfg.get("name"),
        "seeds": seeds,
        "comparator_arm": COMPARATOR_ARM,
        "candidate_arm": PRIMARY_CANDIDATE_ARM,
        "primary_candidate_arm": PRIMARY_CANDIDATE_ARM,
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
            "config_sha256_lf_match": (
                cfg_sha_lf == EXPECTED_CONFIG_LF_SHA256),
            "config_canonical_sha256_match": (
                cfg_sha_canon == EXPECTED_CONFIG_CANONICAL_SHA256),
            "source_manifest_sha256_match": (
                manifest_sha == EXPECTED_SOURCE_MANIFEST_SHA256),
        },
        "gate_rule": {
            "all_runs_required": int(decision["all_runs_required"]),
            "seeds_required": int(decision["seeds_required"]),
            "require_all_per_seed_deltas_negative": bool(
                decision["require_all_per_seed_deltas_negative"]),
            "mean_delta_threshold_nats": threshold,
            "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOL,
            "pass_rule": decision["pass_rule"],
            "fail_rule": decision["fail_rule"],
            "no_data_rule": decision["no_data_rule"],
            "rule": RULE_TEXT,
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
            "no_data_runs": no_data_runs,
            "no_claim": no_claim,
        },
        "caveats": list(decision.get("caveats", [])),
        "no_claim": no_claim,
        "capacity_match": cfg.get("capacity_match"),
        "source_manifest": cfg.get("source_manifest"),
        "base_commit": cfg.get("base_commit"),
        "expected_tokens": tokens,
        "workspace": EXPECTED_WORKSPACE,
        "ttl_hours": EXPECTED_TTL_HOURS,
    }
    return summary, problems


def expected_run_order_from_cfg(cfg: dict) -> list[tuple[str, int]]:
    return [(str(item["arm"]), int(item["seed"]))
            for item in cfg["run_order"]]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--artifacts", required=True,
                    help="directory containing <arm>_s<seed>/{run.json,"
                         "eval.json}")
    ap.add_argument("--out", required=True, help="summary JSON output path")
    ap.add_argument("--config", required=True,
                    help="frozen confirmation config JSON")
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
        tmp.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8")
        os.replace(tmp, out)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise
    print(json.dumps({
        "out": str(out),
        "harness": summary.get("harness"),
        "name": summary.get("name"),
        "seeds": summary.get("seeds"),
        "comparator_arm": summary.get("comparator_arm"),
        "candidate_arm": summary.get("candidate_arm"),
        "integrity_ok": summary["integrity_ok"],
        "problems": problems,
        "overall": summary["overall"],
        "aggregate": {
            "mean_delta_nats": summary["aggregate"].get("mean_delta_nats"),
            "sd_delta_nats": summary["aggregate"].get("sd_delta_nats"),
            "min_delta_nats": summary["aggregate"].get("min_delta_nats"),
            "max_delta_nats": summary["aggregate"].get("max_delta_nats"),
            "per_seed_deltas_nats":
                summary["aggregate"].get("per_seed_deltas_nats"),
            "paired_effect_size_dz": summary["aggregate"].get(
                "paired_effect_size_dz"),
            "capacity_match": summary["aggregate"].get("capacity_match"),
        },
        "seeds_summary": {
            seed: {
                "status": rec["status"],
                "comparator_eval_loss": rec["comparator_eval_loss"],
                "candidate_eval_loss": rec["candidate_eval_loss"],
                "delta_candidate_minus_comparator_nats": rec[
                    "delta_candidate_minus_comparator_nats"],
            }
            for seed, rec in summary["per_seed"].items()
        },
    }, indent=2, sort_keys=True))
    return 0 if summary["integrity_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
