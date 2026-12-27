"""Local aggregation and pre-registered gate for the modern block + Muon
confirmation package.

Reads candidate artifacts ``artifacts/modern_muon_s<seed>/{run.json,eval.json}``
and the paired modern-block AdamW baseline artifacts:

* primary mode ``baseline_mode == "reuse_modern_frozen"``: the 3 frozen paired
  baseline runs (``modern_s<seed>``) and dense reference runs
  (``baseline_s<seed>``) are read from ``--baseline-artifacts`` (defaults to
  the frozen modern-confirmation artifacts directory path pinned in the
  config), and validated fail-closed against the pinned modern config SHA-256,
  the modern artifact schema and the pinned per-file SHA-256s of every
  ``run.json``/``eval.json``.
* fallback mode ``baseline_mode == "paired"``: both ``modern_s<seed>`` and
  ``modern_muon_s<seed>`` are read from ``--artifacts``; dense reference is
  read from ``--baseline-artifacts`` when available (reported, not a gate
  input).

Gate (frozen):

  PASS iff all 6 paired comparison runs are VALID
       AND all 3 per-seed deltas (modern_muon - modern) are strictly < 0
       AND mean(delta) <= -0.01 nats.

Dense reference deltas are always reported when all 3 dense runs validate;
missing dense reference artifacts yield a warning (gate unaffected), while
present-but-corrupt/invalid/mismatched dense artifacts are fail-closed NO-DATA.
Missing or mismatched modern AdamW paired baseline artifacts are fail-closed
NO-DATA in reuse mode (documented paired fallback config
``modernmuon_confirmation_paired_config.json``).

Usage:
  python research/modernmuon_confirmation_aggregate.py \
    --artifacts DIR --config CONFIG.json --out SUMMARY.json \
    [--baseline-artifacts MODCONF_ARTIFACTS_DIR]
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
    from research.modernmuon_confirmation_schema import (
        BASELINE_ARM,
        CANDIDATE_ARM,
        DENSE_ARM,
        EXPECTED_MODERN_CONFIG_SHA256,
        EXPECTED_GATE_RUNS,
        EXPECTED_SEEDS,
        EXPECTED_THRESHOLD_NATS,
        finite_number,
        gate_run_order,
        load_config_file,
        run_id_for,
        validate_config,
        validate_run_artifacts,
    )
except ImportError:  # pragma: no cover - direct script execution
    from modernmuon_confirmation_schema import (  # type: ignore
        BASELINE_ARM,
        CANDIDATE_ARM,
        DENSE_ARM,
        EXPECTED_MODERN_CONFIG_SHA256,
        EXPECTED_GATE_RUNS,
        EXPECTED_SEEDS,
        EXPECTED_THRESHOLD_NATS,
        finite_number,
        gate_run_order,
        load_config_file,
        run_id_for,
        validate_config,
        validate_run_artifacts,
    )

THRESHOLD_FLOAT_TOL = 1e-12
DEFAULT_NO_CLAIM = (
    "Confirmation only: a PASS confirms the modern block + Muon optimizer WIN "
    "over the frozen modern block AdamW baseline on 3 pre-registered fresh "
    "seeds at the frozen 63M/400M-token recipe. It is not a release, "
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


def _file_sha256_or_none(path: Path) -> str | None:
    return sha256_file(path) if path.is_file() else None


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


def _empty_summary(cfg, cfg_path, artifacts, problems, warnings) -> dict:
    no_claim = DEFAULT_NO_CLAIM
    if isinstance(cfg, dict) and isinstance(cfg.get("decision"), dict):
        no_claim = str(cfg["decision"].get("no_claim") or DEFAULT_NO_CLAIM)
    return {
        "schema_version": 1,
        "harness": "modernmuon_confirmation",
        "phase": cfg.get("phase") if isinstance(cfg, dict) else None,
        "round": cfg.get("round") if isinstance(cfg, dict) else None,
        "name": cfg.get("name") if isinstance(cfg, dict) else None,
        "baseline_mode": (cfg.get("baseline_mode")
                          if isinstance(cfg, dict) else None),
        "candidate_arm": CANDIDATE_ARM,
        "baseline_arm": BASELINE_ARM,
        "dense_reference_arm": DENSE_ARM,
        "generated_utc": now_utc(),
        "artifacts_dir": str(artifacts),
        "config_path": str(cfg_path) if cfg_path else None,
        "config_sha256": (_file_sha256_or_none(cfg_path)
                          if cfg_path and cfg_path.is_file() else None),
        "config_validation": {"ok": False, "problems": list(problems)},
        "gate_rule": {
            "all_runs_required": EXPECTED_GATE_RUNS,
            "require_all_per_seed_deltas_negative": True,
            "mean_delta_threshold_nats": EXPECTED_THRESHOLD_NATS,
            "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOL,
            "dense_reference_required_for_gate": False,
            "rule": ("PASS iff all 6 paired runs valid AND all 3 per-seed "
                     "deltas (modern_muon - modern) < 0 AND "
                     "mean(delta) <= -0.01 nats"),
        },
        "integrity_ok": False,
        "problems": list(problems),
        "warnings": list(warnings),
        "runs": {},
        "seeds": {},
        "per_seed_deltas": [],
        "reused_baseline_provenance": {},
        "dense_reference": {
            "complete": False,
            "runs": {},
            "problems": [],
            "warnings": list(warnings),
        },
        "aggregate": {
            "n_seeds": len(EXPECTED_SEEDS),
            "n_runs_total": EXPECTED_GATE_RUNS,
            "n_runs_valid": 0,
            "n_seeds_valid": 0,
            "gate_pass": False,
            "paired_effect_size_note": (
                "Cohen's dz = mean(delta)/sample_sd(delta); None if sd == 0 "
                "or fewer than 2 deltas"),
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
            "dense_reference_complete": False,
            "no_claim": no_claim,
        },
        "caveats": [
            "Configuration failed validation or could not be loaded; "
            "verdict is fail-closed NO-DATA."
        ],
        "no_claim": no_claim,
        "provenance": {},
        "expected_tokens": None,
    }


def aggregate(
    artifacts_dir: str | Path,
    config_path: str | Path | None = None,
    baseline_artifacts_dir: str | Path | None = None,
) -> tuple[dict, list[str]]:
    """Aggregate run artifacts and return ``(summary, problems)``."""
    artifacts = Path(artifacts_dir)
    cfg_path = Path(config_path) if config_path is not None else None
    problems: list[str] = []
    warnings: list[str] = []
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
        summary = _empty_summary(cfg, cfg_path, artifacts, problems, warnings)
        return summary, problems

    phase = cfg["phase"]
    mode = cfg["baseline_mode"]
    candidate_arm = CANDIDATE_ARM
    baseline_arm = BASELINE_ARM
    decision = cfg["decision"]
    threshold = float(decision["mean_delta_threshold_nats"])
    no_claim = str(decision["no_claim"])
    cfg_sha = sha256_file(cfg_path)
    tokens = (int(cfg["recipe"]["steps"]) * int(cfg["recipe"]["batch"])
              * int(cfg["recipe"]["grad_accum"]) * int(cfg["recipe"]["seq"]))
    baseline_expected_params = int(cfg["arms"][baseline_arm]["expected_params"])
    candidate_expected_params = int(
        cfg["arms"][candidate_arm]["expected_params"])
    dense_expected_params = int(cfg["dense_reference"]["expected_params"])
    capacity_baseline_params = int(cfg["capacity_match"]["baseline_params"])
    tolerance_pct = float(cfg["capacity_match"]["tolerance_pct"])

    if not artifacts.is_dir():
        problems.append(f"artifacts directory not found: {artifacts}")

    # Resolve reused baseline artifacts directory.
    baseline_dir_arg = baseline_artifacts_dir
    if baseline_dir_arg is None and mode == "reuse_modern_frozen":
        baseline_dir_arg = cfg["modern_baseline_pin"][
            "default_baseline_artifacts_dir"]
    baseline_dir = Path(baseline_dir_arg) if baseline_dir_arg else None
    if mode == "reuse_modern_frozen":
        if baseline_dir is None or not baseline_dir.is_dir():
            problems.append(
                f"reused modern baseline artifacts directory not found: "
                f"{baseline_dir} (documented fallback: run the paired config "
                f"{cfg.get('counterpart_config')} on a pod)")
    elif mode == "paired" and baseline_dir is not None \
            and not baseline_dir.is_dir():
        warnings.append(
            f"dense reference artifacts directory not found: {baseline_dir}")

    # Validate the 6 paired comparison runs (3 modern AdamW baseline + 3 Muon
    # candidate).
    gate_runs_out: dict[str, dict] = {}
    run_records: dict[str, dict] = {}
    reused_provenance: dict[str, dict] = {}
    for arm_name, seed in gate_run_order(cfg):
        run_id = run_id_for(arm_name, seed)
        if arm_name == baseline_arm and mode == "reuse_modern_frozen":
            run_dir = (baseline_dir / run_id) if baseline_dir else Path(
                "__missing_baseline_dir__") / run_id
            source = "modern"
        else:
            run_dir = artifacts / run_id
            source = "modernmuon"
        rec = validate_run_artifacts(
            cfg, arm_name, seed, run_dir, source=source,
            config_sha256=cfg_sha if source == "modernmuon" else None,
            check_pins=True)
        run_records[run_id] = rec
        problems.extend(rec["problems"])
        if source == "modern":
            reused_provenance[run_id] = {
                "run_id": run_id,
                "arm": arm_name,
                "seed": int(seed),
                "artifacts_dir": str(run_dir.parent),
                "source": source,
                "expected_modern_config_sha256": (
                    EXPECTED_MODERN_CONFIG_SHA256),
                "expected_run_json_sha256": rec.get(
                    "expected_run_json_sha256"),
                "expected_eval_json_sha256": rec.get(
                    "expected_eval_json_sha256"),
                "run_json_sha256": rec.get("run_json_sha256"),
                "eval_json_sha256": rec.get("eval_json_sha256"),
                "sha256_pins_match": bool(
                    rec.get("run_json_sha256") is not None
                    and rec.get("run_json_sha256") == rec.get(
                        "expected_run_json_sha256")
                    and rec.get("eval_json_sha256") is not None
                    and rec.get("eval_json_sha256") == rec.get(
                        "expected_eval_json_sha256")),
                "valid": bool(rec["valid"]),
            }
        eval_entry = rec.get("eval_entry")
        run_obj = rec.get("run")
        gate_runs_out[run_id] = {
            "run_id": run_id,
            "arm": arm_name,
            "seed": int(seed),
            "artifact_source": source,
            "artifact_dir": str(run_dir.parent),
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
            "optimizer_name": rec.get("optimizer_name"),
            "optimizer_config": rec.get("optimizer_config"),
            "corpus_sha256": rec.get("corpus_sha256"),
            "run_json_sha256": rec.get("run_json_sha256"),
            "eval_json_sha256": rec.get("eval_json_sha256"),
            "expected_run_json_sha256": rec.get(
                "expected_run_json_sha256"),
            "expected_eval_json_sha256": rec.get(
                "expected_eval_json_sha256"),
            "eval": eval_entry,
            "run": run_obj,
        }

    # Validate dense reference runs when artifacts are available. Missing
    # dense artifacts are a warning (dense reference is reported, not a gate
    # input and not a required baseline for the muon-vs-adamw gate);
    # present-but-corrupt/invalid/mismatched dense artifacts fail closed.
    dense_dir = baseline_dir
    dense_runs_out: dict[str, dict] = {}
    dense_problems: list[str] = []
    dense_provenance: dict[str, dict] = {}
    dense_available = dense_dir is not None and dense_dir.is_dir()
    if dense_available:
        for seed in [int(s) for s in cfg["seeds"]]:
            run_id = run_id_for(DENSE_ARM, seed)
            run_dir = dense_dir / run_id
            rec = validate_run_artifacts(
                cfg, DENSE_ARM, seed, run_dir, source="modern",
                config_sha256=None, check_pins=True)
            dense_runs_out[run_id] = {
                "run_id": run_id,
                "arm": DENSE_ARM,
                "seed": seed,
                "artifact_source": "modern",
                "artifact_dir": str(run_dir.parent),
                "status": rec["status"],
                "valid": bool(rec["valid"]),
                "problems": rec["problems"],
                "final_eval_loss": rec.get("eval_loss"),
                "eval_loss": rec.get("eval_loss"),
                "ppl": rec.get("ppl"),
                "bpb": rec.get("bpb"),
                "params": rec.get("params"),
                "params_expected": rec.get("params_expected"),
                "train_wall_seconds": rec.get("train_wall_seconds"),
                "tok_s": rec.get("tok_s"),
                "corpus_sha256": rec.get("corpus_sha256"),
                "run_json_sha256": rec.get("run_json_sha256"),
                "eval_json_sha256": rec.get("eval_json_sha256"),
                "expected_run_json_sha256": rec.get(
                    "expected_run_json_sha256"),
                "expected_eval_json_sha256": rec.get(
                    "expected_eval_json_sha256"),
                "eval": rec.get("eval_entry"),
                "run": rec.get("run"),
            }
            if not rec["valid"]:
                if all(str(prob).startswith(f"missing {run_id}/")
                       for prob in rec["problems"]):
                    warnings.append(
                        f"dense reference run {run_id} missing; treating "
                        f"dense reference as incomplete (not a gate input)")
                else:
                    dense_problems.extend(rec["problems"])
            dense_provenance[run_id] = {
                "run_id": run_id,
                "seed": seed,
                "artifacts_dir": str(run_dir.parent),
                "source": "modern",
                "expected_modern_config_sha256": (
                    EXPECTED_MODERN_CONFIG_SHA256),
                "expected_run_json_sha256": rec.get(
                    "expected_run_json_sha256"),
                "expected_eval_json_sha256": rec.get(
                    "expected_eval_json_sha256"),
                "run_json_sha256": rec.get("run_json_sha256"),
                "eval_json_sha256": rec.get("eval_json_sha256"),
                "sha256_pins_match": bool(
                    rec.get("run_json_sha256") is not None
                    and rec.get("run_json_sha256") == rec.get(
                        "expected_run_json_sha256")
                    and rec.get("eval_json_sha256") is not None
                    and rec.get("eval_json_sha256") == rec.get(
                        "expected_eval_json_sha256")),
                "valid": bool(rec["valid"]),
            }
    else:
        warnings.append(
            "dense reference artifacts unavailable; delta_vs_dense reported "
            "as null (dense reference is not a gate input)")

    dense_by_id = {
        rid: rec for rid, rec in dense_runs_out.items()
    }
    dense_complete = bool(
        dense_available and len(dense_by_id) == len(cfg["seeds"])
        and all(rec["valid"] for rec in dense_by_id.values()))
    if dense_problems:
        problems.extend(dense_problems)

    by_id = {rid: rec for rid, rec in run_records.items()}
    seeds_out: dict[str, dict] = {}
    per_seed_deltas: list[float | None] = []
    per_seed_deltas_vs_dense: list[float | None] = []
    per_seed_baseline_vs_dense: list[float | None] = []
    for seed in [int(s) for s in cfg["seeds"]]:
        base_id = run_id_for(baseline_arm, seed)
        cand_id = run_id_for(candidate_arm, seed)
        dense_id = run_id_for(DENSE_ARM, seed)
        base = by_id[base_id]
        cand = by_id[cand_id]
        dense_rec = dense_by_id.get(dense_id)
        dense_valid = bool(dense_rec and dense_rec["valid"]
                           and dense_rec.get("eval_loss") is not None)
        both_valid = bool(base["valid"] and cand["valid"])
        delta = None
        delta_negative = None
        delta_bpb = None
        wall_ratio = None
        tok_s_ratio = None
        cand_vs_dense = None
        base_vs_dense = None
        if both_valid:
            delta = float(cand["eval_loss"]) - float(base["eval_loss"])
            delta_negative = delta < 0.0
            if finite_number(base.get("bpb")) \
                    and finite_number(cand.get("bpb")):
                delta_bpb = float(cand["bpb"]) - float(base["bpb"])
            wall_ratio = _ratio(cand.get("train_wall_seconds"),
                                base.get("train_wall_seconds"))
            tok_s_ratio = _ratio(cand.get("tok_s"), base.get("tok_s"))
        if dense_valid and cand.get("eval_loss") is not None:
            cand_vs_dense = (float(cand["eval_loss"])
                             - float(dense_rec["eval_loss"]))
        if dense_valid and base.get("eval_loss") is not None:
            base_vs_dense = (float(base["eval_loss"])
                             - float(dense_rec["eval_loss"]))
        per_seed_deltas.append(delta)
        per_seed_deltas_vs_dense.append(cand_vs_dense)
        per_seed_baseline_vs_dense.append(base_vs_dense)
        seeds_out[str(seed)] = {
            "seed": seed,
            "status": "VALID" if both_valid else "NO-DATA",
            "both_runs_valid": both_valid,
            "baseline_run_id": base_id,
            "baseline_arm": baseline_arm,
            "baseline_artifact_source": base.get("source"),
            "candidate_run_id": cand_id,
            "candidate_arm": candidate_arm,
            "candidate_artifact_source": cand.get("source"),
            "dense_run_id": dense_id,
            "dense_reference_valid": dense_valid,
            "baseline_eval_loss": base.get("eval_loss") if both_valid else None,
            "candidate_eval_loss": (
                cand.get("eval_loss") if both_valid else None),
            "delta_candidate_minus_baseline_nats": delta,
            "delta_muon_minus_adamw_nats": delta,
            "delta_negative": delta_negative,
            "dense_eval_loss": (dense_rec.get("eval_loss")
                                if dense_valid else None),
            "delta_candidate_minus_dense_nats": cand_vs_dense,
            "delta_baseline_minus_dense_nats": base_vs_dense,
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
                baseline_arm: base.get("params"),
                candidate_arm: cand.get("params"),
                DENSE_ARM: (dense_rec.get("params")
                            if dense_rec is not None else None),
            },
        }

    all_valid = (len(run_records) == EXPECTED_GATE_RUNS
                 and all(rec["valid"] for rec in run_records.values()))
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
                     and mean_lte_threshold and not problems)
    if not all_valid or problems:
        verdict = "NO-DATA"
    else:
        verdict = "PASS" if gate_pass else "FAIL"
    no_data_runs = [rec["run_id"] for rec in run_records.values()
                    if not rec["valid"]]
    no_data_runs.extend(rec["run_id"] for rec in dense_by_id.values()
                        if not rec["valid"])

    base_recs = [by_id[run_id_for(baseline_arm, int(s))]
                 for s in cfg["seeds"]]
    cand_recs = [by_id[run_id_for(candidate_arm, int(s))]
                 for s in cfg["seeds"]]
    dense_recs = [dense_by_id.get(run_id_for(DENSE_ARM, int(s)))
                  for s in cfg["seeds"]]
    mean_base_loss = _mean([r.get("eval_loss") for r in base_recs
                            if r["valid"]])
    mean_cand_loss = _mean([r.get("eval_loss") for r in cand_recs
                            if r["valid"]])
    mean_dense_loss = _mean([
        r.get("eval_loss") for r in dense_recs
        if r is not None and r["valid"]]) if dense_complete else None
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

    valid_cand_dense = [d for d in per_seed_deltas_vs_dense
                        if finite_number(d)]
    valid_base_dense = [d for d in per_seed_baseline_vs_dense
                        if finite_number(d)]
    mean_cand_minus_dense = _mean(valid_cand_dense) if valid_cand_dense else None
    mean_base_minus_dense = _mean(valid_base_dense) if valid_base_dense else None
    dense_summary = {
        "complete": bool(dense_complete),
        "available": bool(dense_available),
        "artifacts_dir": str(dense_dir) if dense_dir else None,
        "n_runs_valid": sum(1 for r in dense_by_id.values() if r["valid"]),
        "n_runs_expected": len(cfg["seeds"]),
        "mean_dense_eval_loss": mean_dense_loss,
        "per_seed_delta_candidate_minus_dense_nats": (
            per_seed_deltas_vs_dense),
        "per_seed_delta_baseline_minus_dense_nats": (
            per_seed_baseline_vs_dense),
        "mean_delta_candidate_minus_dense_nats": mean_cand_minus_dense,
        "mean_delta_baseline_minus_dense_nats": mean_base_minus_dense,
        "runs": dense_runs_out,
        "provenance": dense_provenance,
        "problems": dense_problems,
        "warnings": [] if dense_complete else list(warnings),
    }

    delta_params_vs_dense = candidate_expected_params - capacity_baseline_params
    delta_params_pct_vs_dense = (100.0 * delta_params_vs_dense
                                 / capacity_baseline_params
                                 if capacity_baseline_params > 0 else None)
    delta_params_muon_vs_adamw = (candidate_expected_params
                                  - baseline_expected_params)
    capacity_out = {
        "baseline_params": capacity_baseline_params,
        "paired_baseline_arm": baseline_arm,
        "paired_baseline_params": baseline_expected_params,
        "candidate_params": candidate_expected_params,
        "dense_reference_params": dense_expected_params,
        "delta_params_candidate_minus_paired_baseline": (
            delta_params_muon_vs_adamw),
        "delta_params_candidate_minus_dense": delta_params_vs_dense,
        "delta_pct_vs_dense": delta_params_pct_vs_dense,
        "tolerance_pct": tolerance_pct,
        "within_tolerance": (
            delta_params_pct_vs_dense is not None
            and abs(delta_params_pct_vs_dense) <= tolerance_pct + 1e-12
            and abs(delta_params_muon_vs_adamw)
            <= tolerance_pct / 100.0 * capacity_baseline_params),
        "all_runs_actual_params_match_expected": all(
            r.get("params") == r.get("params_expected")
            and r.get("capacity_matched") is True
            for r in run_records.values()) and (
            all(r.get("params") == r.get("params_expected")
                for r in dense_by_id.values()) if dense_complete else True),
        "criterion": cfg["capacity_match"]["criterion"],
        "muon_vs_adamw_params_equal": (
            candidate_expected_params == baseline_expected_params),
    }

    aggregate_out = {
        "n_seeds": len(cfg["seeds"]),
        "n_runs_total": EXPECTED_GATE_RUNS,
        "n_runs_valid": sum(1 for rec in run_records.values() if rec["valid"]),
        "n_seeds_valid": n_valid_seeds,
        "per_seed_deltas_nats": per_seed_deltas,
        "per_seed_deltas_muon_minus_adamw_nats": per_seed_deltas,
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
        "mean_dense_eval_loss": mean_dense_loss,
        "baseline_arm": baseline_arm,
        "candidate_arm": candidate_arm,
        "dense_reference_arm": DENSE_ARM,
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
        "delta_vs_dense_summary": {
            "complete": bool(dense_complete),
            "mean_dense_eval_loss": mean_dense_loss,
            "mean_delta_candidate_minus_dense_nats": mean_cand_minus_dense,
            "mean_delta_baseline_minus_dense_nats": mean_base_minus_dense,
            "per_seed_deltas_candidate_minus_dense_nats": (
                per_seed_deltas_vs_dense),
            "per_seed_deltas_baseline_minus_dense_nats": (
                per_seed_baseline_vs_dense),
        },
        "params": {
            baseline_arm: baseline_expected_params,
            candidate_arm: candidate_expected_params,
            DENSE_ARM: dense_expected_params,
        },
        "capacity_match": capacity_out,
        "gate_pass": gate_pass,
    }

    summary = {
        "schema_version": 1,
        "harness": "modernmuon_confirmation",
        "phase": phase,
        "round": cfg.get("round"),
        "name": cfg.get("name"),
        "baseline_mode": mode,
        "candidate_arm": candidate_arm,
        "baseline_arm": baseline_arm,
        "dense_reference_arm": DENSE_ARM,
        "generated_utc": now_utc(),
        "artifacts_dir": str(artifacts),
        "baseline_artifacts_dir": str(baseline_dir) if baseline_dir else None,
        "config_path": str(cfg_path) if cfg_path else None,
        "config_sha256": cfg_sha,
        "config_validation": {"ok": True, "problems": []},
        "gate_rule": {
            "all_runs_required": int(decision["all_runs_required"]),
            "require_all_per_seed_deltas_negative": bool(
                decision["require_all_per_seed_deltas_negative"]),
            "mean_delta_threshold_nats": threshold,
            "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOL,
            "dense_reference_required_for_gate": bool(
                decision.get("dense_reference_required_for_gate", False)),
            "pass_rule": decision["pass_rule"],
            "fail_rule": decision["fail_rule"],
            "no_data_rule": decision["no_data_rule"],
            "fallback_rule": decision.get("fallback_rule"),
            "rule": (
                f"PASS iff all 6 paired runs valid AND all 3 per-seed deltas "
                f"({candidate_arm} - {baseline_arm}) < 0 AND "
                f"mean(delta) <= -0.01 nats"),
        },
        "integrity_ok": not problems,
        "problems": problems,
        "warnings": warnings,
        "runs": gate_runs_out,
        "reused_baseline_provenance": reused_provenance,
        "dense_reference": dense_summary,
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
            "dense_reference_complete": bool(dense_complete),
            "no_claim": no_claim,
        },
        "caveats": list(decision.get("caveats", [])),
        "no_claim": no_claim,
        "provenance": {
            "modern_reference": cfg.get("modern_reference"),
            "modern_baseline_pin": cfg.get("modern_baseline_pin"),
            "baseline_mode": mode,
            "counterpart_config": cfg.get("counterpart_config"),
            "optimizer": cfg.get("optimizer"),
        },
        "capacity_match": cfg.get("capacity_match"),
        "expected_tokens": tokens,
    }
    return summary, problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--artifacts", required=True,
                    help="directory containing <arm>_s<seed>/{run.json,"
                         "eval.json} for the candidate (and paired baseline "
                         "when baseline_mode=paired)")
    ap.add_argument("--out", required=True, help="summary JSON output path")
    ap.add_argument("--config", required=True,
                    help="frozen confirmation config JSON")
    ap.add_argument("--baseline-artifacts", default=None,
                    help="frozen modern-confirmation artifacts directory "
                         "containing modern_s<seed>/ and baseline_s<seed>/ "
                         "(defaults to config modern pin path in reuse mode)")
    args = ap.parse_args()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    # Remove any stale summary/tmp up front so timeout/error cannot leave an
    # old verdict at --out; write to a temp file then atomically replace.
    for stale in (out, tmp):
        if stale.exists():
            stale.unlink()
    try:
        summary, problems = aggregate(
            args.artifacts, config_path=args.config,
            baseline_artifacts_dir=args.baseline_artifacts)
        tmp.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8")
        os.replace(tmp, out)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise
    print(json.dumps({
        "out": str(out),
        "phase": summary.get("phase"),
        "baseline_mode": summary.get("baseline_mode"),
        "candidate_arm": summary.get("candidate_arm"),
        "integrity_ok": summary["integrity_ok"],
        "problems": problems,
        "warnings": summary.get("warnings"),
        "overall": summary["overall"],
        "aggregate": {
            "mean_delta_nats": summary["aggregate"].get("mean_delta_nats"),
            "sd_delta_nats": summary["aggregate"].get("sd_delta_nats"),
            "min_delta_nats": summary["aggregate"].get("min_delta_nats"),
            "max_delta_nats": summary["aggregate"].get("max_delta_nats"),
            "paired_effect_size_dz": summary["aggregate"].get(
                "paired_effect_size_dz"),
            "delta_vs_dense_summary": summary["aggregate"].get(
                "delta_vs_dense_summary"),
            "capacity_match": summary["aggregate"].get("capacity_match"),
        },
        "seeds": {
            seed: {
                "status": rec["status"],
                "baseline_eval_loss": rec["baseline_eval_loss"],
                "candidate_eval_loss": rec["candidate_eval_loss"],
                "delta_muon_minus_adamw_nats": rec[
                    "delta_candidate_minus_baseline_nats"],
                "delta_candidate_minus_dense_nats": rec[
                    "delta_candidate_minus_dense_nats"],
                "delta_baseline_minus_dense_nats": rec[
                    "delta_baseline_minus_dense_nats"],
            }
            for seed, rec in summary["seeds"].items()
        },
    }, indent=2, sort_keys=True))
    return 0 if summary["integrity_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
