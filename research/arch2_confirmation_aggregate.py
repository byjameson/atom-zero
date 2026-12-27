"""Local aggregation and pre-registered gate for one Architecture Screen 2
capacity-matched multi-seed confirmation phase.

Reads per-run ``artifacts/<arm>_s<seed>/{run.json,eval.json}`` produced by
``research/arch2_confirmation_runner.py``, validates them fail-closed against
the frozen phase config, computes paired per-seed and aggregate deltas
``candidate - baseline`` (with capacity-match details), and applies the frozen
gate:

  PASS iff all 6 runs are VALID
       AND all 3 per-seed deltas (candidate - baseline) are strictly < 0
       AND mean(delta) <= -0.01 nats.

Otherwise ``FAIL`` when all 6 runs are valid (gate not met), or ``NO-DATA``
when any run is missing/corrupt/schema-invalid (fail-closed; never PASS).

Usage:
  python research/arch2_confirmation_aggregate.py \
    --artifacts DIR --config PHASE_CONFIG.json --out SUMMARY.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
from datetime import datetime, timezone
from pathlib import Path

try:
    from research.arch2_confirmation_schema import (
        EXPECTED_ALL_RUNS_REQUIRED,
        EXPECTED_SEEDS,
        EXPECTED_THRESHOLD_NATS,
        finite_number,
        load_config_file,
        run_id_for,
        validate_config,
        validate_run_artifacts,
    )
except ImportError:  # pragma: no cover - direct script execution
    from arch2_confirmation_schema import (  # type: ignore
        EXPECTED_ALL_RUNS_REQUIRED,
        EXPECTED_SEEDS,
        EXPECTED_THRESHOLD_NATS,
        finite_number,
        load_config_file,
        run_id_for,
        validate_config,
        validate_run_artifacts,
    )

# Float-representation tolerance only (1e-12 nats, far below the 0.01 gate):
# ensures an exact -0.01 boundary mean passes despite loss subtraction
# rounding.
THRESHOLD_FLOAT_TOL = 1e-12
DEFAULT_NO_CLAIM = (
    "Confirmation only: a PASS confirms the Screen 2 architecture WIN on 3 "
    "pre-registered fresh seeds at the frozen 63M/400M-token recipe and "
    "protocol with capacity-matched parameters. It is not a release, "
    "capability, ASI/RSI or Terminal-Bench claim."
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


def _candidate_arm(cfg: dict) -> str:
    arms = [name for name in cfg.get("arms", {}) if name != "baseline"]
    return arms[0] if len(arms) == 1 else "candidate"


def aggregate(
    artifacts_dir: str | Path,
    config_path: str | Path | None = None,
) -> tuple[dict, list[str]]:
    """Aggregate run artifacts and return ``(summary, problems)``.

    ``problems`` is empty iff the config is valid and all 6 runs are VALID.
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
        summary = {
            "schema_version": 1,
            "harness": "arch2_confirmation",
            "phase": cfg.get("phase") if isinstance(cfg, dict) else None,
            "round": cfg.get("round") if isinstance(cfg, dict) else None,
            "name": cfg.get("name") if isinstance(cfg, dict) else None,
            "candidate_arm": None,
            "generated_utc": now_utc(),
            "artifacts_dir": str(artifacts),
            "config_path": str(cfg_path) if cfg_path else None,
            "config_sha256": (sha256_file(cfg_path)
                              if cfg_path and cfg_path.is_file() else None),
            "config_validation": {
                "ok": False,
                "problems": ([cfg_err] if cfg_err else [])
                + cfg_validation_problems,
            },
            "gate_rule": {
                "all_runs_required": EXPECTED_ALL_RUNS_REQUIRED,
                "require_all_per_seed_deltas_negative": True,
                "mean_delta_threshold_nats": EXPECTED_THRESHOLD_NATS,
                "rule": ("PASS iff all 6 runs valid AND all 3 per-seed "
                         "deltas < 0 AND mean(delta) <= -0.01 nats"),
            },
            "integrity_ok": False,
            "problems": problems,
            "runs": {},
            "seeds": {},
            "per_seed_deltas": [],
            "aggregate": {
                "n_seeds": len(EXPECTED_SEEDS),
                "n_runs_total": EXPECTED_ALL_RUNS_REQUIRED,
                "n_runs_valid": 0,
                "n_seeds_valid": 0,
                "gate_pass": False,
                "paired_effect_size_note": (
                    "Cohen's dz = mean(delta)/sample_sd(delta); None if "
                    "sd == 0 or fewer than 2 deltas"),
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
        }
        return summary, problems

    if not artifacts.is_dir():
        problems.append(f"artifacts directory not found: {artifacts}")

    phase = cfg["phase"]
    candidate_arm = _candidate_arm(cfg)
    decision = cfg["decision"]
    threshold = float(decision["mean_delta_threshold_nats"])
    no_claim = str(decision["no_claim"])
    expected_order = [(str(item["arm"]), int(item["seed"]))
                      for item in cfg["run_order"]]
    tokens = (int(cfg["recipe"]["steps"]) * int(cfg["recipe"]["batch"])
              * int(cfg["recipe"]["grad_accum"])
              * int(cfg["recipe"]["seq"]))
    baseline_expected_params = int(cfg["arms"]["baseline"]["expected_params"])
    candidate_expected_params = int(cfg["arms"][candidate_arm]["expected_params"])
    tolerance_pct = float(cfg["capacity_match"]["tolerance_pct"])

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
            "phase": phase,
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
            "corpus_sha256": rec.get("corpus_sha256"),
            "eval": eval_entry,
            "run": run_obj,
        }

    by_id = {rec["run_id"]: rec for rec in run_records}
    seeds_out: dict[str, dict] = {}
    per_seed_deltas: list[float | None] = []
    for seed in [int(s) for s in cfg["seeds"]]:
        base_id = run_id_for("baseline", seed)
        cand_id = run_id_for(candidate_arm, seed)
        base = by_id[base_id]
        cand = by_id[cand_id]
        both_valid = bool(base["valid"] and cand["valid"])
        delta = None
        delta_negative = None
        delta_bpb = None
        wall_ratio = None
        tok_s_ratio = None
        if both_valid:
            delta = float(cand["eval_loss"]) - float(base["eval_loss"])
            delta_negative = delta < 0.0
            if finite_number(base.get("bpb")) \
                    and finite_number(cand.get("bpb")):
                delta_bpb = float(cand["bpb"]) - float(base["bpb"])
            wall_ratio = _ratio(cand.get("train_wall_seconds"),
                                base.get("train_wall_seconds"))
            tok_s_ratio = _ratio(cand.get("tok_s"), base.get("tok_s"))
        per_seed_deltas.append(delta)
        seeds_out[str(seed)] = {
            "seed": seed,
            "phase": phase,
            "status": "VALID" if both_valid else "NO-DATA",
            "both_runs_valid": both_valid,
            "baseline_run_id": base_id,
            "candidate_run_id": cand_id,
            "arm": candidate_arm,
            "baseline_eval_loss": base.get("eval_loss") if both_valid else None,
            "candidate_eval_loss": (
                cand.get("eval_loss") if both_valid else None),
            "delta_candidate_minus_baseline_nats": delta,
            "delta_negative": delta_negative,
            "baseline_bpb": base.get("bpb") if both_valid else None,
            "candidate_bpb": cand.get("bpb") if both_valid else None,
            "delta_bpb_candidate_minus_baseline": delta_bpb,
            "baseline_ppl": base.get("ppl") if both_valid else None,
            "candidate_ppl": cand.get("ppl") if both_valid else None,
            "baseline_wall_seconds": (
                base.get("train_wall_seconds") if both_valid else None),
            "candidate_wall_seconds": (
                cand.get("train_wall_seconds") if both_valid else None),
            "wall_ratio_candidate_over_baseline": wall_ratio,
            "baseline_tok_s": base.get("tok_s") if both_valid else None,
            "candidate_tok_s": cand.get("tok_s") if both_valid else None,
            "tok_s_ratio_candidate_over_baseline": tok_s_ratio,
            "params": {
                "baseline": base.get("params"),
                candidate_arm: cand.get("params"),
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
        all_valid and len(valid_deltas) == len(cfg["seeds"])
        and all(float(d) < 0.0 for d in valid_deltas))
    mean_lte_threshold = (
        all_valid and len(valid_deltas) == len(cfg["seeds"])
        and mean_delta is not None
        and mean_delta <= threshold + THRESHOLD_FLOAT_TOL)
    gate_pass = bool(all_valid and all_deltas_negative
                     and mean_lte_threshold)
    verdict = ("PASS" if gate_pass else "FAIL") if all_valid else "NO-DATA"
    no_data_runs = [rec["run_id"] for rec in run_records
                    if not rec["valid"]]

    base_recs = [by_id[run_id_for("baseline", int(s))]
                 for s in cfg["seeds"]]
    cand_recs = [by_id[run_id_for(candidate_arm, int(s))]
                 for s in cfg["seeds"]]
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
    mean_bpb_delta = None
    if mean_base_bpb is not None and mean_cand_bpb is not None:
        mean_bpb_delta = mean_cand_bpb - mean_base_bpb
    mean_rel_delta_pct = None
    if mean_delta is not None and mean_base_loss is not None \
            and mean_base_loss > 0:
        mean_rel_delta_pct = 100.0 * mean_delta / mean_base_loss

    delta_params = candidate_expected_params - baseline_expected_params
    delta_params_pct = (100.0 * delta_params / baseline_expected_params
                        if baseline_expected_params > 0 else None)
    capacity_out = {
        "baseline_params": baseline_expected_params,
        "candidate_params": candidate_expected_params,
        "delta_params_candidate_minus_baseline": delta_params,
        "delta_pct_vs_baseline": delta_params_pct,
        "tolerance_pct": tolerance_pct,
        "within_tolerance": (
            delta_params_pct is not None
            and abs(delta_params_pct) <= tolerance_pct + 1e-12),
        "all_runs_actual_params_match_expected": all(
            r.get("params") == r.get("params_expected")
            and r.get("capacity_matched") is True for r in run_records),
        "criterion": cfg["capacity_match"]["criterion"],
    }

    aggregate_out = {
        "n_seeds": len(cfg["seeds"]),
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
        "mean_delta_percent_of_mean_baseline": mean_rel_delta_pct,
        "mean_baseline_eval_loss": mean_base_loss,
        "mean_candidate_eval_loss": mean_cand_loss,
        "candidate_arm": candidate_arm,
        "mean_delta_bpb": mean_bpb_delta,
        "mean_baseline_bpb": mean_base_bpb,
        "mean_candidate_bpb": mean_cand_bpb,
        "mean_baseline_ppl": mean_base_ppl,
        "mean_candidate_ppl": mean_cand_ppl,
        "mean_baseline_wall_seconds": mean_base_wall,
        "mean_candidate_wall_seconds": mean_cand_wall,
        "mean_wall_ratio_candidate_over_baseline": _ratio(
            mean_cand_wall, mean_base_wall),
        "mean_baseline_tok_s": mean_base_tok_s,
        "mean_candidate_tok_s": mean_cand_tok_s,
        "mean_tok_s_ratio_candidate_over_baseline": _ratio(
            mean_cand_tok_s, mean_base_tok_s),
        "params": {
            "baseline": baseline_expected_params,
            candidate_arm: candidate_expected_params,
        },
        "capacity_match": capacity_out,
        "gate_pass": gate_pass,
    }

    summary = {
        "schema_version": 1,
        "harness": "arch2_confirmation",
        "phase": phase,
        "round": cfg.get("round"),
        "name": cfg.get("name"),
        "candidate_arm": candidate_arm,
        "generated_utc": now_utc(),
        "artifacts_dir": str(artifacts),
        "config_path": str(cfg_path) if cfg_path else None,
        "config_sha256": (sha256_file(cfg_path)
                          if cfg_path and cfg_path.is_file() else None),
        "config_validation": {"ok": True, "problems": []},
        "gate_rule": {
            "all_runs_required": int(decision["all_runs_required"]),
            "require_all_per_seed_deltas_negative": bool(
                decision["require_all_per_seed_deltas_negative"]),
            "mean_delta_threshold_nats": threshold,
            "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOL,
            "pass_rule": decision["pass_rule"],
            "fail_rule": decision["fail_rule"],
            "no_data_rule": decision["no_data_rule"],
            "rule": (
                f"PASS iff all 6 runs valid AND all 3 per-seed deltas "
                f"({candidate_arm} - baseline) < 0 AND mean(delta) <= -0.01 "
                f"nats"),
        },
        "integrity_ok": not problems,
        "problems": problems,
        "runs": runs_out,
        "seeds": seeds_out,
        "per_seed_deltas": per_seed_deltas,
        "aggregate": aggregate_out,
        "overall": {
            "verdict": verdict,
            "gate_pass": gate_pass,
            "conditions": {
                "config_valid": True,
                "all_6_runs_valid": bool(all_valid),
                "all_3_per_seed_deltas_negative": bool(all_deltas_negative),
                "mean_delta_lte_minus_0_01": bool(mean_lte_threshold),
            },
            "no_data_runs": no_data_runs,
            "no_claim": no_claim,
        },
        "caveats": list(decision.get("caveats", [])),
        "no_claim": no_claim,
        "screen2_reference": cfg.get("screen2_reference"),
        "capacity_match": cfg.get("capacity_match"),
        "expected_tokens": tokens,
    }
    return summary, problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--artifacts", required=True,
                    help="directory containing <arm>_s<seed>/{run.json,"
                         "eval.json}")
    ap.add_argument("--out", required=True, help="summary JSON output path")
    ap.add_argument("--config", required=True,
                    help="frozen phase confirmation config JSON")
    args = ap.parse_args()

    summary, problems = aggregate(args.artifacts,
                                  config_path=args.config)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    candidate_arm = summary.get("candidate_arm")
    print(json.dumps({
        "out": str(out),
        "phase": summary.get("phase"),
        "candidate_arm": candidate_arm,
        "integrity_ok": summary["integrity_ok"],
        "problems": problems,
        "overall": summary["overall"],
        "aggregate": {
            "mean_delta_nats": summary["aggregate"].get("mean_delta_nats"),
            "sd_delta_nats": summary["aggregate"].get("sd_delta_nats"),
            "min_delta_nats": summary["aggregate"].get("min_delta_nats"),
            "max_delta_nats": summary["aggregate"].get("max_delta_nats"),
            "paired_effect_size_dz": summary["aggregate"].get(
                "paired_effect_size_dz"),
            "capacity_match": summary["aggregate"].get("capacity_match"),
        },
        "seeds": {
            seed: {
                "status": rec["status"],
                "baseline_eval_loss": rec["baseline_eval_loss"],
                "candidate_eval_loss": rec["candidate_eval_loss"],
                "delta_candidate_minus_baseline_nats": rec[
                    "delta_candidate_minus_baseline_nats"],
            }
            for seed, rec in summary["seeds"].items()
        },
    }, indent=2, sort_keys=True))
    return 0 if summary["integrity_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
