"""Local aggregation and pre-registered gate for the Modern block + Gated
DeltaNet stack single-seed screen.

Reads per-run ``artifacts/<arm>_s<seed>/{run.json,eval.json}`` produced by
``research/modern_deltanet_screen_runner.py``, validates them fail-closed
against the frozen screen config, computes the primary modern_deltanet vs
dense delta, additivity diagnostics against the modern and deltanet reference
arms, capacity-match details, tok/s and peak memory, and applies the frozen
gate:

  PASS iff all 4 runs are VALID
       AND modern_deltanet - dense <= -0.01 nats
       AND modern_deltanet - min(modern, deltanet) <= +0.01 nats.

Otherwise ``FAIL`` when all 4 runs are valid (gate not met), or ``NO-DATA``
when any run is missing/corrupt/schema-invalid (fail-closed; never PASS).

Usage:
  python research/modern_deltanet_screen_aggregate.py \
    --artifacts DIR --config SCREEN_CONFIG.json --out SUMMARY.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

try:
    from research.modern_deltanet_screen_schema import (
        BASELINE_ARM,
        EXPECTED_ALL_RUNS_REQUIRED,
        EXPECTED_ARMS,
        EXPECTED_HARNESS,
        EXPECTED_NONINFERIORITY_TOLERANCE_NATS,
        EXPECTED_PRIMARY_THRESHOLD_NATS,
        EXPECTED_SEED,
        PRIMARY_CANDIDATE_ARM,
        REFERENCE_ARMS,
        finite_number,
        load_config_file,
        run_id_for,
        validate_config,
        validate_run_artifacts,
    )
except ImportError:  # pragma: no cover - direct script execution
    from modern_deltanet_screen_schema import (  # type: ignore
        BASELINE_ARM,
        EXPECTED_ALL_RUNS_REQUIRED,
        EXPECTED_ARMS,
        EXPECTED_HARNESS,
        EXPECTED_NONINFERIORITY_TOLERANCE_NATS,
        EXPECTED_PRIMARY_THRESHOLD_NATS,
        EXPECTED_SEED,
        PRIMARY_CANDIDATE_ARM,
        REFERENCE_ARMS,
        finite_number,
        load_config_file,
        run_id_for,
        validate_config,
        validate_run_artifacts,
    )

THRESHOLD_FLOAT_TOL = 1e-12
DEFAULT_NO_CLAIM = (
    "Pre-registered single-seed screen only: a PASS promotes modern_deltanet "
    "to a separate multi-seed confirmation at the frozen 400M-token recipe. "
    "It is not a release, confirmation, capability, ASI/RSI or Terminal-Bench "
    "claim."
)


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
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


def _invalid_config_summary(cfg, cfg_path, artifacts, problems):
    return {
        "schema_version": 1,
        "harness": EXPECTED_HARNESS,
        "name": cfg.get("name") if isinstance(cfg, dict) else None,
        "round": cfg.get("round") if isinstance(cfg, dict) else None,
        "seed": cfg.get("seed") if isinstance(cfg, dict) else None,
        "primary_candidate_arm": PRIMARY_CANDIDATE_ARM,
        "baseline_arm": BASELINE_ARM,
        "reference_arms": list(REFERENCE_ARMS),
        "generated_utc": now_utc(),
        "artifacts_dir": str(artifacts),
        "config_path": str(cfg_path) if cfg_path else None,
        "config_sha256": (sha256_file(cfg_path)
                          if cfg_path and cfg_path.is_file() else None),
        "config_validation": {"ok": False, "problems": list(problems)},
        "gate_rule": {
            "all_runs_required": EXPECTED_ALL_RUNS_REQUIRED,
            "primary_threshold_nats": EXPECTED_PRIMARY_THRESHOLD_NATS,
            "noninferiority_tolerance_nats": (
                EXPECTED_NONINFERIORITY_TOLERANCE_NATS),
            "rule": (
                "PASS iff all 4 runs VALID AND modern_deltanet - dense <= "
                "-0.01 nats AND modern_deltanet - min(modern, deltanet) <= "
                "+0.01 nats"),
        },
        "integrity_ok": False,
        "problems": list(problems),
        "runs": {},
        "arms": {},
        "aggregate": {
            "n_runs_total": EXPECTED_ALL_RUNS_REQUIRED,
            "n_runs_valid": 0,
            "primary_delta_nats": None,
            "mean_delta_nats": None,
            "primary_gate_pass": False,
            "additivity_noninferior": False,
            "additivity": {
                "reference_arms": list(REFERENCE_ARMS),
                "primary_vs_modern_nats": None,
                "primary_vs_deltanet_nats": None,
                "primary_vs_best_single_arm_nats": None,
                "best_single_arm": None,
                "best_single_arm_eval_loss": None,
                "noninferiority_tolerance_nats": (
                    EXPECTED_NONINFERIORITY_TOLERANCE_NATS),
                "within_noninferiority": False,
            },
            "gate_pass": False,
        },
        "overall": {
            "verdict": "NO-DATA",
            "gate_pass": False,
            "primary_gate_pass": False,
            "additivity_noninferior": False,
            "conditions": {
                "config_valid": False,
                "all_4_runs_valid": False,
                "primary_modern_deltanet_vs_dense_lte_minus_0_01": False,
                "modern_deltanet_noninferior_to_best_single_arm": False,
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
    """Aggregate screen artifacts and return ``(summary, problems)``.

    ``problems`` is empty iff the config is valid and all 4 runs are VALID.
    Missing/corrupt/invalid runs still produce a summary with verdict
    ``NO-DATA``; the gate never PASSes on partial or invalid data.
    """
    artifacts = Path(artifacts_dir)
    cfg_path = Path(config_path) if config_path is not None else None
    problems: list[str] = []
    cfg, cfg_err = (load_config_file(cfg_path)
                    if cfg_path is not None else (None, "config not found"))
    cfg_validation_problems: list[str] = []
    if cfg_err:
        problems.append(cfg_err)
    elif cfg is not None:
        cfg_validation_problems = validate_config(cfg)
        problems.extend(cfg_validation_problems)
    config_ok = (not cfg_err and not cfg_validation_problems
                 and isinstance(cfg, dict))
    if not config_ok:
        return _invalid_config_summary(
            cfg, cfg_path, artifacts,
            ([cfg_err] if cfg_err else []) + cfg_validation_problems), problems

    if not artifacts.is_dir():
        problems.append(f"artifacts directory not found: {artifacts}")

    decision = cfg["decision"]
    primary_threshold = float(decision["primary_threshold_nats"])
    noninf_tol = float(decision["noninferiority_tolerance_nats"])
    no_claim = str(decision["no_claim"])
    seed = int(cfg["seed"])
    tokens = (int(cfg["recipe"]["steps"]) * int(cfg["recipe"]["batch"])
              * int(cfg["recipe"]["grad_accum"])
              * int(cfg["recipe"]["seq"]))
    baseline_params = int(cfg["arms"][BASELINE_ARM]["expected_params"])
    tolerance_pct = float(cfg["capacity_match"]["tolerance_pct"])

    runs_out: dict[str, dict] = {}
    records: dict[str, dict] = {}
    for arm_name in EXPECTED_ARMS:
        run_id = run_id_for(arm_name, seed)
        rec = validate_run_artifacts(cfg, arm_name, seed,
                                     artifacts / run_id)
        records[arm_name] = rec
        problems.extend(rec["problems"])
        eval_entry = rec.get("eval_entry")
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
            "run": rec.get("run"),
        }

    dense = records[BASELINE_ARM]
    primary = records[PRIMARY_CANDIDATE_ARM]
    dense_loss = dense.get("eval_loss") if dense["valid"] else None
    primary_loss = primary.get("eval_loss") if primary["valid"] else None
    primary_delta = (float(primary_loss) - float(dense_loss)
                     if finite_number(primary_loss)
                     and finite_number(dense_loss) else None)
    primary_threshold_met = (
        all(records[a]["valid"] for a in EXPECTED_ARMS)
        and primary_delta is not None
        and primary_delta <= primary_threshold + THRESHOLD_FLOAT_TOL)

    ref_losses = {}
    for arm_name in REFERENCE_ARMS:
        rec = records[arm_name]
        if rec["valid"] and finite_number(rec.get("eval_loss")):
            ref_losses[arm_name] = float(rec["eval_loss"])
    best_ref_arm = (min(ref_losses, key=ref_losses.get)
                    if len(ref_losses) == len(REFERENCE_ARMS) else None)
    best_ref_loss = ref_losses[best_ref_arm] if best_ref_arm else None
    delta_vs_modern = (
        float(primary_loss) - float(ref_losses["modern"])
        if finite_number(primary_loss) and "modern" in ref_losses else None)
    delta_vs_deltanet = (
        float(primary_loss) - float(ref_losses["deltanet"])
        if finite_number(primary_loss) and "deltanet" in ref_losses else None)
    delta_vs_best = (
        float(primary_loss) - best_ref_loss
        if finite_number(primary_loss) and best_ref_loss is not None else None)
    all_valid = (
        len(records) == EXPECTED_ALL_RUNS_REQUIRED
        and all(rec["valid"] for rec in records.values()))
    within_noninferiority = (
        primary_loss is not None and best_ref_loss is not None
        and float(primary_loss) <= best_ref_loss + noninf_tol
        + THRESHOLD_FLOAT_TOL)
    additivity_noninferior = bool(all_valid and within_noninferiority)
    gate_pass = bool(all_valid and primary_threshold_met
                     and additivity_noninferior)
    verdict = ("PASS" if gate_pass else "FAIL") if all_valid else "NO-DATA"
    no_data_runs = [records[a]["run_id"] for a in EXPECTED_ARMS
                    if not records[a]["valid"]]

    arms_out: dict[str, dict] = {}
    for arm_name in EXPECTED_ARMS:
        rec = records[arm_name]
        run_obj = rec.get("run") if isinstance(rec.get("run"), dict) else {}
        loss = rec.get("eval_loss") if rec["valid"] else None
        delta = (float(loss) - float(dense_loss)
                 if finite_number(loss) and finite_number(dense_loss)
                 else None)
        wall = rec.get("train_wall_seconds") if rec["valid"] else None
        tok_s = rec.get("tok_s") if rec["valid"] else None
        peak = rec.get("peak_memory_mib") if rec["valid"] else None
        arms_out[arm_name] = {
            "arm": arm_name,
            "status": rec["status"],
            "valid": bool(rec["valid"]),
            "problems": rec["problems"],
            "final_eval_loss": loss,
            "delta_vs_dense_nats": delta,
            "within_primary_threshold": (
                float(loss) <= float(dense_loss) + primary_threshold
                + THRESHOLD_FLOAT_TOL
                if finite_number(loss) and finite_number(dense_loss) else None),
            "ppl": rec.get("ppl") if rec["valid"] else None,
            "bpb": rec.get("bpb") if rec["valid"] else None,
            "params": rec.get("params"),
            "params_expected": rec.get("params_expected"),
            "params_match": rec.get("params_match"),
            "capacity_matched": rec.get("capacity_matched"),
            "train_wall_seconds": wall,
            "tok_s": tok_s,
            "peak_memory_mib": peak,
            "peak_gpu_memory_mib": rec.get("peak_gpu_memory_mib"),
            "peak_rss_mb": rec.get("peak_rss_mb"),
            "wall_ratio_vs_dense": _ratio(
                wall, records[BASELINE_ARM].get("train_wall_seconds")),
            "tok_s_ratio_vs_dense": _ratio(
                tok_s, records[BASELINE_ARM].get("tok_s")),
            "peak_memory_ratio_vs_dense": _ratio(
                peak, records[BASELINE_ARM].get("peak_memory_mib")),
            "cli_args": run_obj.get("cli_args"),
            "architecture_config": (
                (rec.get("eval_entry") or {}).get("config")
                if isinstance(rec.get("eval_entry"), dict) else None),
            "run": run_obj,
            "eval": rec.get("eval_entry"),
        }

    per_arm_metrics = {}
    for arm_name, rec in arms_out.items():
        per_arm_metrics[arm_name] = {
            "eval_loss": rec.get("final_eval_loss"),
            "delta_vs_dense_nats": rec.get("delta_vs_dense_nats"),
            "bpb": rec.get("bpb"),
            "ppl": rec.get("ppl"),
            "params": rec.get("params"),
            "train_wall_seconds": rec.get("train_wall_seconds"),
            "tok_s": rec.get("tok_s"),
            "peak_memory_mib": rec.get("peak_memory_mib"),
            "peak_gpu_memory_mib": rec.get("peak_gpu_memory_mib"),
            "peak_rss_mb": rec.get("peak_rss_mb"),
            "status": rec.get("status"),
        }

    capacity_out = {
        "baseline_params": baseline_params,
        "tolerance_pct": tolerance_pct,
        "arms": {
            arm_name: {
                "expected_params": int(cfg["arms"][arm_name]["expected_params"]),
                "actual_params": records[arm_name].get("params"),
                "actual_matches_expected": (
                    records[arm_name].get("params")
                    == int(cfg["arms"][arm_name]["expected_params"])),
                "capacity_matched": bool(
                    records[arm_name].get("capacity_matched")),
                "delta_params_vs_baseline": (
                    int(cfg["arms"][arm_name]["expected_params"])
                    - baseline_params),
                "delta_pct_vs_baseline": (
                    100.0
                    * (int(cfg["arms"][arm_name]["expected_params"])
                       - baseline_params) / baseline_params),
            }
            for arm_name in EXPECTED_ARMS
        },
        "all_runs_actual_params_match_expected": all(
            records[a].get("params")
            == int(cfg["arms"][a]["expected_params"])
            and records[a].get("capacity_matched") is True
            for a in EXPECTED_ARMS),
        "criterion": cfg["capacity_match"]["criterion"],
    }

    additivity_out = {
        "reference_arms": list(REFERENCE_ARMS),
        "primary_arm": PRIMARY_CANDIDATE_ARM,
        "primary_eval_loss": primary_loss,
        "dense_eval_loss": dense_loss,
        "primary_delta_vs_dense_nats": primary_delta,
        "primary_threshold_nats": primary_threshold,
        "primary_beats_dense_by_threshold": bool(primary_threshold_met),
        "primary_vs_modern_nats": delta_vs_modern,
        "primary_vs_deltanet_nats": delta_vs_deltanet,
        "best_single_arm": best_ref_arm,
        "best_single_arm_eval_loss": best_ref_loss,
        "primary_vs_best_single_arm_nats": delta_vs_best,
        "noninferiority_tolerance_nats": noninf_tol,
        "within_noninferiority_vs_modern": (
            bool(delta_vs_modern <= noninf_tol + THRESHOLD_FLOAT_TOL)
            if delta_vs_modern is not None else None),
        "within_noninferiority_vs_deltanet": (
            bool(delta_vs_deltanet <= noninf_tol + THRESHOLD_FLOAT_TOL)
            if delta_vs_deltanet is not None else None),
        "within_noninferiority_vs_best_single_arm": bool(
            within_noninferiority) if all_valid else False,
        "additivity_noninferior": additivity_noninferior,
        "diagnostic_status": (
            "NO-DATA" if not all_valid else
            "NON_INFERIOR" if additivity_noninferior else
            "WORSE_THAN_BEST_SINGLE_ARM"),
    }

    aggregate_out = {
        "n_runs_total": len(records),
        "n_runs_valid": sum(1 for rec in records.values() if rec["valid"]),
        "n_arms_required": EXPECTED_ALL_RUNS_REQUIRED,
        "seed": seed,
        "primary_candidate_arm": PRIMARY_CANDIDATE_ARM,
        "baseline_arm": BASELINE_ARM,
        "primary_delta_nats": primary_delta,
        "mean_delta_nats": primary_delta,
        "threshold_nats": primary_threshold,
        "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOL,
        "primary_threshold_met": bool(primary_threshold_met),
        "primary_gate_pass": bool(all_valid and primary_threshold_met),
        "additivity_noninferior": additivity_noninferior,
        "additivity": additivity_out,
        "primary": {
            "candidate_arm": PRIMARY_CANDIDATE_ARM,
            "baseline_arm": BASELINE_ARM,
            "candidate_eval_loss": primary_loss,
            "baseline_eval_loss": dense_loss,
            "delta_candidate_minus_baseline_nats": primary_delta,
            "threshold_nats": primary_threshold,
            "beats_dense_by_threshold": bool(primary_threshold_met),
        },
        "per_arm": per_arm_metrics,
        "params": {
            arm_name: int(cfg["arms"][arm_name]["expected_params"])
            for arm_name in EXPECTED_ARMS
        },
        "capacity_match": capacity_out,
        "gate_pass": gate_pass,
    }

    summary = {
        "schema_version": 1,
        "harness": EXPECTED_HARNESS,
        "name": cfg.get("name"),
        "round": cfg.get("round"),
        "seed": seed,
        "primary_candidate_arm": PRIMARY_CANDIDATE_ARM,
        "baseline_arm": BASELINE_ARM,
        "reference_arms": list(REFERENCE_ARMS),
        "generated_utc": now_utc(),
        "artifacts_dir": str(artifacts),
        "config_path": str(cfg_path) if cfg_path else None,
        "config_sha256": (sha256_file(cfg_path)
                          if cfg_path and cfg_path.is_file() else None),
        "config_validation": {"ok": True, "problems": []},
        "gate_rule": {
            "all_runs_required": int(decision["all_runs_required"]),
            "primary_threshold_nats": primary_threshold,
            "noninferiority_tolerance_nats": noninf_tol,
            "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOL,
            "pass_rule": decision["pass_rule"],
            "fail_rule": decision["fail_rule"],
            "no_data_rule": decision["no_data_rule"],
            "rule": (
                "PASS iff all 4 runs valid AND modern_deltanet - dense <= "
                "-0.01 nats AND modern_deltanet - min(modern, deltanet) <= "
                "+0.01 nats"),
        },
        "integrity_ok": not problems,
        "problems": problems,
        "runs": runs_out,
        "arms": arms_out,
        "aggregate": aggregate_out,
        "overall": {
            "verdict": verdict,
            "gate_pass": gate_pass,
            "primary_gate_pass": bool(all_valid and primary_threshold_met),
            "additivity_noninferior": additivity_noninferior,
            "conditions": {
                "config_valid": True,
                "all_4_runs_valid": bool(all_valid),
                "primary_modern_deltanet_vs_dense_lte_minus_0_01": bool(
                    primary_threshold_met),
                "modern_deltanet_noninferior_to_best_single_arm": bool(
                    additivity_noninferior),
            },
            "no_data_runs": no_data_runs,
            "no_claim": no_claim,
        },
        "caveats": list(decision.get("caveats", [])),
        "no_claim": no_claim,
        "capacity_match": cfg.get("capacity_match"),
        "expected_tokens": tokens,
    }
    return summary, problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--artifacts", required=True,
                    help="directory containing <arm>_s<seed>/{run.json,"
                         "eval.json}")
    ap.add_argument("--out", required=True, help="summary JSON output path")
    ap.add_argument("--config", required=True,
                    help="frozen screen config JSON")
    args = ap.parse_args(argv)

    summary, problems = aggregate(args.artifacts,
                                  config_path=args.config)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(out),
        "harness": summary.get("harness"),
        "seed": summary.get("seed"),
        "primary_candidate_arm": summary.get("primary_candidate_arm"),
        "integrity_ok": summary["integrity_ok"],
        "problems": problems,
        "overall": summary["overall"],
        "aggregate": {
            "primary_delta_nats": summary["aggregate"].get(
                "primary_delta_nats"),
            "primary_gate_pass": summary["aggregate"].get(
                "primary_gate_pass"),
            "additivity_noninferior": summary["aggregate"].get(
                "additivity_noninferior"),
            "additivity": summary["aggregate"].get("additivity"),
            "capacity_match": summary["aggregate"].get("capacity_match"),
            "per_arm": summary["aggregate"].get("per_arm"),
        },
    }, indent=2, sort_keys=True))
    return 0 if summary["integrity_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
