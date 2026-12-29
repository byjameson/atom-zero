"""Local fail-closed aggregation and pre-registered retention/non-inferiority
gate for the 3-seed paired modern-block confirmation.

Reads per-run ``artifacts/<arm>_s<seed>/{run.json,eval.json}`` produced by
``research/modern_retention_confirmation_runner.py`` for four arms
(``modern_full`` comparator copies plus ``loo_rmsnorm``, ``loo_value_residual``
primary retention candidates and exploratory combined ``loo_both``) on three
fresh seeds 20270108-20270110 (12 runs total), validates them fail-closed
against the frozen confirmation config (including frozen config SHA-256,
source manifest SHA-256, per-run identity/order/CLI/corpus/config/checkpoint
metadata, extra artifact directories and duplicate/missing runs), computes
paired per-seed deltas ``candidate - modern_full`` and descriptive statistics,
and applies the frozen decision rule:

  Integrity requires all 12 expected runs VALID, no missing/extra/corrupt/
  invalid artifacts and a valid frozen config. For each candidate arm:
  NONINFERIOR iff mean(delta_s) <= +0.01 nats AND every one of the 3 per-seed
  deltas delta_s <= +0.01 nats (1e-12 float-representation tolerance only);
  otherwise RETAINED (default retain). Any integrity problem => fail-closed
  NO-DATA, never NONINFERIOR. This is a non-inferiority/retention gate, NOT a
  significance test and NOT a superiority claim. ``loo_both`` uses the same
  gate but is labeled exploratory/combined (prospective evidence only, not a
  replicated screen). Throughput/wall/peak-memory are descriptive context only.

Exit code convention: 0 when ``integrity_ok`` is true (complete validated data,
whether candidates are NONINFERIOR or RETAINED), 1 on NO-DATA / config
validation failure / any integrity problem. Summary is always written
atomically (stale --out/tmp removed first, tmp + os.replace).

Usage:
  python research/modern_retention_confirmation_aggregate.py \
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
    from research.modern_retention_confirmation_schema import (
        CANDIDATE_ARMS,
        COMPARATOR_ARM,
        EXPECTED_ALL_RUNS_REQUIRED,
        EXPECTED_ARMS,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_HARNESS,
        EXPECTED_NAME,
        EXPECTED_ROUND,
        EXPECTED_SEEDS,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        EXPECTED_TTL_HOURS,
        EXPECTED_WORKSPACE,
        EXPLORATORY_CANDIDATE_ARM,
        PRIMARY_CANDIDATE_ARMS,
        RETENTION_MARGIN_NATS,
        THRESHOLD_FLOAT_TOLERANCE_NATS,
        config_canonical_sha256,
        expected_tokens,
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
    from modern_retention_confirmation_schema import (  # type: ignore
        CANDIDATE_ARMS,
        COMPARATOR_ARM,
        EXPECTED_ALL_RUNS_REQUIRED,
        EXPECTED_ARMS,
        EXPECTED_CONFIG_CANONICAL_SHA256,
        EXPECTED_CONFIG_LF_SHA256,
        EXPECTED_HARNESS,
        EXPECTED_NAME,
        EXPECTED_ROUND,
        EXPECTED_SEEDS,
        EXPECTED_SOURCE_MANIFEST_SHA256,
        EXPECTED_TTL_HOURS,
        EXPECTED_WORKSPACE,
        EXPLORATORY_CANDIDATE_ARM,
        PRIMARY_CANDIDATE_ARMS,
        RETENTION_MARGIN_NATS,
        THRESHOLD_FLOAT_TOLERANCE_NATS,
        config_canonical_sha256,
        expected_tokens,
        finite_number,
        frozen_config_problems,
        lf_normalized_sha256,
        load_config_file,
        run_id_for,
        source_manifest_sha256,
        validate_config,
        validate_run_artifacts,
    )

DEFAULT_NO_CLAIM = (
    "Pre-registered 3-seed paired retention/non-inferiority confirmation "
    "only: decisions only state whether dropping a component is "
    "quality-noninferior within the frozen +0.01-nat margin versus paired "
    "modern_full. Not a significance test, not a superiority claim, does not "
    "show a component is unnecessary or harmful, and does not show the modern "
    "block is replaced. Not a release, capability, ASI/RSI or Terminal-Bench "
    "claim."
)
RULE_TEXT = (
    "NONINFERIOR iff all 12 runs are VALID (integrity_ok=true) AND "
    "mean(delta_s) <= +0.01 nats AND every one of the 3 per-seed deltas "
    "delta_s = candidate - modern_full <= +0.01 nats (1e-12 float tolerance "
    "only); otherwise RETAINED (default retain). Integrity failure => "
    "NO-DATA, never NONINFERIOR."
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


def expected_run_order_from_cfg(cfg: dict) -> list[tuple[str, int]]:
    return [(str(item["arm"]), int(item["seed"]))
            for item in cfg["run_order"]]


def _empty_contrast(arm_name: str, cfg: dict | None = None,
                    decision: str = "NO-DATA") -> dict:
    arm_cfg = (cfg or {}).get("arms", {}).get(arm_name, {}) \
        if isinstance(cfg, dict) else {}
    exploratory = arm_name == EXPLORATORY_CANDIDATE_ARM
    return {
        "arm": arm_name,
        "role": arm_cfg.get("role"),
        "classification": (
            "exploratory_combined" if exploratory
            else "primary_retention_candidate"),
        "is_primary": arm_name in PRIMARY_CANDIDATE_ARMS,
        "is_exploratory": exploratory,
        "replicated_screen_candidate": bool(
            arm_cfg.get("replicated_screen_candidate", not exploratory)),
        "prospective_evidence_only": exploratory,
        "dropped_component": arm_cfg.get("dropped_component"),
        "params": arm_cfg.get("expected_params"),
        "params_expected": arm_cfg.get("expected_params"),
        "decision": decision,
        "status": decision,
        "noninferior": False,
        "gate_pass": False,
        "retained": decision == "RETAINED",
        "supported_for_simplification": False,
        "noninferiority_margin_nats": RETENTION_MARGIN_NATS,
        "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOLERANCE_NATS,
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
        "conditions": {
            "all_runs_valid": False,
            "all_three_seeds_valid": False,
            "all_per_seed_deltas_lte_margin": False,
            "mean_delta_lte_margin": False,
            "integrity_ok": False,
        },
        "mean_comparator_eval_loss": None,
        "mean_candidate_eval_loss": None,
        "descriptive_context": {
            "gate_inputs": False,
            "note": "Throughput/wall/peak-memory are descriptive context "
                    "only and are not gate inputs.",
        },
    }


def _base_gate_rule(cfg: dict | None) -> dict:
    decision = (cfg or {}).get("decision", {}) \
        if isinstance(cfg, dict) else {}
    return {
        "all_runs_required": EXPECTED_ALL_RUNS_REQUIRED,
        "seeds_required": len(EXPECTED_SEEDS),
        "comparator_arm": COMPARATOR_ARM,
        "candidate_arms": list(CANDIDATE_ARMS),
        "primary_candidate_arms": list(PRIMARY_CANDIDATE_ARMS),
        "exploratory_candidate_arm": EXPLORATORY_CANDIDATE_ARM,
        "retention_margin_nats": RETENTION_MARGIN_NATS,
        "noninferiority_margin_nats": RETENTION_MARGIN_NATS,
        "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOLERANCE_NATS,
        "direction": (
            "paired per-seed delta_s = eval_loss(candidate, s) - "
            "eval_loss(modern_full, s) on the same seed s"),
        "not_a_significance_test": True,
        "not_a_superiority_claim": True,
        "no_multiplicity_adjustment": True,
        "throughput_is_gate_input": False,
        "rule": RULE_TEXT,
        "noninferior_rule": decision.get("noninferior_rule"),
        "retain_rule": decision.get("retain_rule"),
        "no_data_rule": decision.get("no_data_rule"),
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
    contrasts = {arm: _empty_contrast(arm, cfg) for arm in CANDIDATE_ARMS}
    return {
        "schema_version": 1,
        "harness": EXPECTED_HARNESS,
        "round": EXPECTED_ROUND,
        "name": cfg.get("name") if isinstance(cfg, dict) else None,
        "seeds": (list(cfg.get("seeds"))
                  if isinstance(cfg, dict)
                  and isinstance(cfg.get("seeds"), list)
                  else list(EXPECTED_SEEDS)),
        "comparator_arm": COMPARATOR_ARM,
        "candidate_arms": list(CANDIDATE_ARMS),
        "primary_candidate_arms": list(PRIMARY_CANDIDATE_ARMS),
        "exploratory_candidate_arm": EXPLORATORY_CANDIDATE_ARM,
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
        "gate_rule": _base_gate_rule(cfg),
        "integrity_ok": False,
        "integrity_status": "FAILED",
        "problems": list(problems),
        "extra_artifact_dirs": [],
        "runs": {},
        "per_seed": {},
        "per_seed_deltas": {arm: [] for arm in CANDIDATE_ARMS},
        "contrasts": contrasts,
        "primary_contrasts": {arm: contrasts[arm]
                              for arm in PRIMARY_CANDIDATE_ARMS},
        "exploratory_contrast": contrasts[EXPLORATORY_CANDIDATE_ARM],
        "aggregate": {
            "n_seeds": len(EXPECTED_SEEDS),
            "n_runs_total": EXPECTED_ALL_RUNS_REQUIRED,
            "n_runs_valid": 0,
            "n_seeds_valid": 0,
            "comparator_arm": COMPARATOR_ARM,
            "comparator_mean_eval_loss": None,
            "candidate_mean_eval_losses": {arm: None
                                           for arm in CANDIDATE_ARMS},
        },
        "overall": {
            "verdict": "NO-DATA",
            "integrity_ok": False,
            "primary_decisions": {arm: "NO-DATA"
                                  for arm in PRIMARY_CANDIDATE_ARMS},
            "exploratory_decision": "NO-DATA",
            "noninferior_candidates": [],
            "retained_candidates": [],
            "no_data_candidates": list(CANDIDATE_ARMS),
            "conditions": {
                "config_valid": False,
                "all_12_runs_valid": False,
                "all_3_seeds_valid": False,
                "no_extra_artifacts": False,
                "integrity_ok": False,
            },
            "no_claim": DEFAULT_NO_CLAIM,
            "exploratory_note": (
                "loo_both is an exploratory/combined arm, prospective "
                "evidence only, not a replicated screen."),
        },
        "caveats": [
            "Configuration failed validation or could not be loaded; "
            "verdict is fail-closed NO-DATA and never NONINFERIOR."],
        "no_claim": DEFAULT_NO_CLAIM,
        "multiple_comparison_note": None,
        "expected_tokens": 400031744,
        "workspace": EXPECTED_WORKSPACE,
        "ttl_hours": EXPECTED_TTL_HOURS,
    }


def aggregate(artifacts_dir: str | Path,
              config_path: str | Path | None = None
              ) -> tuple[dict, list[str]]:
    """Aggregate confirmation artifacts and return ``(summary, problems)``.

    ``problems`` is empty iff the frozen config is valid, all 12 runs are VALID
    and there are no extra/missing/corrupt/invalid run artifacts. Missing/
    corrupt/extra/invalid runs still produce a summary with verdict ``NO-DATA``
    and per-candidate decision ``NO-DATA`` (never NONINFERIOR).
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
    margin = float(decision["retention_margin_nats"])
    tol = float(decision["threshold_float_tolerance_nats"])
    no_claim = str(decision["no_claim"])
    seeds = [int(s) for s in cfg["seeds"]]
    tokens = expected_tokens(cfg)
    baseline_params = int(cfg["capacity_match"]["baseline_params"])
    tolerance_pct = float(cfg["capacity_match"]["tolerance_pct"])
    comparator_params = int(cfg["arms"][COMPARATOR_ARM]["expected_params"])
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
            "corpus_sha256": rec.get("corpus_sha256"),
            "run_json_sha256": rec.get("run_json_sha256"),
            "eval_json_sha256": rec.get("eval_json_sha256"),
            "eval": eval_entry,
            "run": run_obj,
        }

    # Fail-closed extra/duplicate artifact detection: any unexpected directory
    # under artifacts/ (e.g. wrong arm, wrong seed, duplicate copy) invalidates
    # the whole confirmation.
    extra_dirs: list[str] = []
    if artifacts.is_dir():
        known = set(expected_ids)
        for child in sorted(artifacts.iterdir()):
            if child.is_dir() and child.name not in known:
                extra_dirs.append(child.name)
                problems.append(
                    f"unexpected extra artifact directory: {child.name}")
    if extra_dirs:
        for rid in expected_ids:
            if rid in runs_out:
                runs_out[rid].setdefault("problems", [])
    by_id = {rec["run_id"]: rec for rec in run_records}
    all_runs_valid = (
        len(run_records) == EXPECTED_ALL_RUNS_REQUIRED
        and all(rec["valid"] for rec in run_records))
    no_extra_artifacts = not extra_dirs
    integrity_ok = bool(not problems and frozen_sha_ok and all_runs_valid
                        and no_extra_artifacts)

    seeds_out: dict[str, dict] = {}
    per_seed_deltas_by_arm: dict[str, list[float | None]] = {
        arm: [] for arm in CANDIDATE_ARMS}
    for seed in seeds:
        comparator_id = run_id_for(COMPARATOR_ARM, seed)
        base = by_id[comparator_id]
        base_valid = bool(base["valid"])
        candidates_out: dict[str, dict] = {}
        seed_runs_valid = 1 if base_valid else 0
        all_four_valid = base_valid
        for arm_name in CANDIDATE_ARMS:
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
                all_four_valid = False
            candidates_out[arm_name] = {
                "run_id": cand_id,
                "arm": arm_name,
                "valid": cand_valid,
                "status": "VALID" if cand_valid else "NO-DATA",
                "eval_loss": (cand.get("eval_loss") if both_valid else None),
                "candidate_eval_loss": (
                    cand.get("eval_loss") if both_valid else None),
                "comparator_eval_loss": (
                    base.get("eval_loss") if both_valid else None),
                "delta_candidate_minus_comparator_nats": delta,
                "delta_nats": delta,
                "delta_lte_margin": (
                    (delta <= margin + tol) if delta is not None else None),
                "params": cand.get("params"),
                "params_expected": cand.get("params_expected"),
                "params_match": cand.get("params_match"),
                "train_wall_seconds": cand.get("train_wall_seconds"),
                "tok_s": cand.get("tok_s"),
                "peak_memory_mib": cand.get("peak_memory_mib"),
            }
        seeds_out[str(seed)] = {
            "seed": seed,
            "status": "VALID" if all_four_valid else "NO-DATA",
            "all_four_runs_valid": all_four_valid,
            "runs_valid": seed_runs_valid,
            "comparator_arm": COMPARATOR_ARM,
            "comparator_run_id": comparator_id,
            "comparator_valid": base_valid,
            "comparator_status": "VALID" if base_valid else "NO-DATA",
            "comparator_eval_loss": (
                base.get("eval_loss") if base_valid else None),
            "comparator_params": base.get("params"),
            "candidates": candidates_out,
        }

    def contrast_for(arm_name: str) -> dict:
        deltas = per_seed_deltas_by_arm[arm_name]
        valid_deltas = [d for d in deltas if finite_number(d)]
        all_three_valid = (
            len(deltas) == len(seeds) == 3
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
        all_lte = bool(
            all_three_valid
            and all(float(d) <= margin + tol for d in valid_deltas))
        mean_lte = bool(
            all_three_valid and mean_delta is not None
            and mean_delta <= margin + tol)
        if not integrity_ok or not all_three_valid:
            decision_label = "NO-DATA"
        elif all_lte and mean_lte:
            decision_label = "NONINFERIOR"
        else:
            decision_label = "RETAINED"
        noninferior = decision_label == "NONINFERIOR"
        cand_recs = [by_id[run_id_for(arm_name, s)] for s in seeds]
        comp_recs = [by_id[run_id_for(COMPARATOR_ARM, s)] for s in seeds]
        mean_cand_loss = _mean(
            [r.get("eval_loss") for r in cand_recs if r["valid"]])
        mean_comp_loss = _mean(
            [r.get("eval_loss") for r in comp_recs if r["valid"]])
        mean_cand_bpb = _mean(
            [r.get("bpb") for r in cand_recs if r["valid"]])
        mean_comp_bpb = _mean(
            [r.get("bpb") for r in comp_recs if r["valid"]])
        mean_cand_ppl = _mean(
            [r.get("ppl") for r in cand_recs if r["valid"]])
        mean_comp_ppl = _mean(
            [r.get("ppl") for r in comp_recs if r["valid"]])
        mean_cand_wall = _mean(
            [r.get("train_wall_seconds") for r in cand_recs if r["valid"]])
        mean_comp_wall = _mean(
            [r.get("train_wall_seconds") for r in comp_recs if r["valid"]])
        mean_cand_tok_s = _mean(
            [r.get("tok_s") for r in cand_recs if r["valid"]])
        mean_comp_tok_s = _mean(
            [r.get("tok_s") for r in comp_recs if r["valid"]])
        mean_cand_peak = _mean(
            [r.get("peak_memory_mib") for r in cand_recs if r["valid"]])
        mean_comp_peak = _mean(
            [r.get("peak_memory_mib") for r in comp_recs if r["valid"]])
        mean_bpb_delta = (mean_cand_bpb - mean_comp_bpb
                          if mean_cand_bpb is not None
                          and mean_comp_bpb is not None else None)
        arm_cfg = cfg["arms"][arm_name]
        exploratory = arm_name == EXPLORATORY_CANDIDATE_ARM
        per_seed_contrast = {}
        for seed in seeds:
            comp = by_id[run_id_for(COMPARATOR_ARM, seed)]
            cand = by_id[run_id_for(arm_name, seed)]
            both = bool(comp["valid"] and cand["valid"])
            per_seed_contrast[str(seed)] = {
                "seed": seed,
                "status": "VALID" if both else "NO-DATA",
                "comparator_eval_loss": (
                    comp.get("eval_loss") if both else None),
                "candidate_eval_loss": (
                    cand.get("eval_loss") if both else None),
                "delta_nats": (
                    float(cand["eval_loss"]) - float(comp["eval_loss"])
                    if both else None),
                "comparator_wall_seconds": (
                    comp.get("train_wall_seconds") if both else None),
                "candidate_wall_seconds": (
                    cand.get("train_wall_seconds") if both else None),
                "comparator_tok_s": comp.get("tok_s") if both else None,
                "candidate_tok_s": cand.get("tok_s") if both else None,
                "comparator_peak_memory_mib": (
                    comp.get("peak_memory_mib") if both else None),
                "candidate_peak_memory_mib": (
                    cand.get("peak_memory_mib") if both else None),
            }
        conditions = {
            "all_runs_valid": bool(all_runs_valid),
            "all_three_seeds_valid": bool(all_three_valid),
            "all_per_seed_deltas_lte_margin": bool(all_lte),
            "mean_delta_lte_margin": bool(mean_lte),
            "integrity_ok": bool(integrity_ok),
        }
        contrast = {
            "arm": arm_name,
            "role": arm_cfg.get("role"),
            "classification": (
                "exploratory_combined" if exploratory
                else "primary_retention_candidate"),
            "is_primary": arm_name in PRIMARY_CANDIDATE_ARMS,
            "is_exploratory": exploratory,
            "replicated_screen_candidate": bool(
                arm_cfg.get("replicated_screen_candidate")),
            "prospective_evidence_only": exploratory,
            "dropped_component": arm_cfg.get("dropped_component"),
            "params": cand_recs[0].get("params_expected"),
            "params_expected": arm_cfg.get("expected_params"),
            "decision": decision_label,
            "status": decision_label,
            "noninferior": bool(noninferior),
            "gate_pass": bool(noninferior),
            "retained": decision_label == "RETAINED",
            "supported_for_simplification": bool(noninferior),
            "noninferiority_margin_nats": margin,
            "threshold_float_tolerance_nats": tol,
            "per_seed_deltas_nats": deltas,
            "per_seed": per_seed_contrast,
            "n_seeds_valid": len(valid_deltas),
            "mean_delta_nats": mean_delta,
            "sd_delta_nats": sd_delta,
            "sd_method": "sample standard deviation (ddof=1)",
            "paired_effect_size_dz": dz,
            "dz": dz,
            "paired_effect_size_note": (
                "Cohen's dz = mean(delta)/sample_sd(delta); None if sd == 0 "
                "or fewer than 2 deltas"),
            "min_delta_nats": min_delta,
            "max_delta_nats": max_delta,
            "conditions": conditions,
            "mean_comparator_eval_loss": mean_comp_loss,
            "mean_candidate_eval_loss": mean_cand_loss,
            "mean_delta_bpb": mean_bpb_delta,
            "mean_comparator_bpb": mean_comp_bpb,
            "mean_candidate_bpb": mean_cand_bpb,
            "mean_comparator_ppl": mean_comp_ppl,
            "mean_candidate_ppl": mean_cand_ppl,
            "descriptive_context": {
                "gate_inputs": False,
                "note": "Throughput/wall/peak-memory are descriptive context "
                        "only (candidate vs paired modern_full), not gate "
                        "inputs.",
                "mean_comparator_wall_seconds": mean_comp_wall,
                "mean_candidate_wall_seconds": mean_cand_wall,
                "mean_wall_ratio_candidate_over_comparator": _ratio(
                    mean_cand_wall, mean_comp_wall),
                "mean_comparator_tok_s": mean_comp_tok_s,
                "mean_candidate_tok_s": mean_cand_tok_s,
                "mean_tok_s_ratio_candidate_over_comparator": _ratio(
                    mean_cand_tok_s, mean_comp_tok_s),
                "mean_comparator_peak_memory_mib": mean_comp_peak,
                "mean_candidate_peak_memory_mib": mean_cand_peak,
                "mean_peak_memory_ratio_candidate_over_comparator": _ratio(
                    mean_cand_peak, mean_comp_peak),
            },
            "evidence_note": (
                "Exploratory/combined arm not present in the single-seed "
                "ablation: same frozen gate, supported for simplification "
                "only if NONINFERIOR and reported as prospective evidence, "
                "not as a replicated screen."
                if exploratory else
                "Primary ablation retention candidate: decision only states "
                "whether dropping this component stayed within the frozen "
                "+0.01-nat margin on three fresh seeds; not a significance "
                "or superiority claim and does not show the component is "
                "unnecessary or harmful."),
        }
        return contrast

    contrasts = {arm: contrast_for(arm) for arm in CANDIDATE_ARMS}
    primary_contrasts = {arm: contrasts[arm]
                         for arm in PRIMARY_CANDIDATE_ARMS}
    exploratory_contrast = contrasts[EXPLORATORY_CANDIDATE_ARM]

    n_runs_valid = sum(1 for rec in run_records if rec["valid"])
    n_seeds_valid = sum(
        1 for seed in seeds
        if all(by_id[run_id_for(a, seed)]["valid"]
               for a in EXPECTED_ARMS))
    comparator_recs = [by_id[run_id_for(COMPARATOR_ARM, s)] for s in seeds]
    comparator_mean = _mean(
        [r.get("eval_loss") for r in comparator_recs if r["valid"]])
    candidate_mean_losses = {
        arm: _mean([by_id[run_id_for(arm, s)].get("eval_loss")
                    for s in seeds
                    if by_id[run_id_for(arm, s)]["valid"]])
        for arm in CANDIDATE_ARMS
    }
    aggregate_out = {
        "n_seeds": len(seeds),
        "n_runs_total": len(run_records),
        "n_runs_valid": n_runs_valid,
        "n_seeds_valid": n_seeds_valid,
        "comparator_arm": COMPARATOR_ARM,
        "comparator_mean_eval_loss": comparator_mean,
        "candidate_mean_eval_losses": candidate_mean_losses,
        "candidate_mean_deltas_nats": {
            arm: contrasts[arm]["mean_delta_nats"]
            for arm in CANDIDATE_ARMS
        },
        "candidate_decisions": {
            arm: contrasts[arm]["decision"] for arm in CANDIDATE_ARMS
        },
        "capacity_params": {
            arm: int(cfg["arms"][arm]["expected_params"])
            for arm in EXPECTED_ARMS
        },
        "paired_delta_params_vs_comparator": {
            arm: int(cfg["arms"][arm]["expected_params"]) - comparator_params
            for arm in CANDIDATE_ARMS
        },
        "baseline_params": baseline_params,
        "tolerance_pct": tolerance_pct,
    }

    noninferior_candidates = [arm for arm in CANDIDATE_ARMS
                              if contrasts[arm]["decision"] == "NONINFERIOR"]
    retained_candidates = [arm for arm in CANDIDATE_ARMS
                           if contrasts[arm]["decision"] == "RETAINED"]
    no_data_candidates = [arm for arm in CANDIDATE_ARMS
                          if contrasts[arm]["decision"] == "NO-DATA"]
    if not integrity_ok:
        verdict = "NO-DATA"
    elif len(noninferior_candidates) == len(CANDIDATE_ARMS):
        verdict = "ALL_NONINFERIOR"
    elif len(retained_candidates) == len(CANDIDATE_ARMS):
        verdict = "ALL_RETAINED"
    else:
        verdict = "MIXED"

    overall = {
        "verdict": verdict,
        "integrity_ok": bool(integrity_ok),
        "primary_decisions": {
            arm: contrasts[arm]["decision"]
            for arm in PRIMARY_CANDIDATE_ARMS
        },
        "exploratory_decision": exploratory_contrast["decision"],
        "noninferior_candidates": noninferior_candidates,
        "retained_candidates": retained_candidates,
        "no_data_candidates": no_data_candidates,
        "conditions": {
            "config_valid": True,
            "all_12_runs_valid": bool(all_runs_valid),
            "all_3_seeds_valid": bool(n_seeds_valid == len(seeds)),
            "no_extra_artifacts": bool(no_extra_artifacts),
            "integrity_ok": bool(integrity_ok),
        },
        "no_claim": no_claim,
        "exploratory_note": decision.get("exploratory_note"),
    }

    summary = {
        "schema_version": 1,
        "harness": EXPECTED_HARNESS,
        "round": EXPECTED_ROUND,
        "name": cfg.get("name"),
        "seeds": seeds,
        "comparator_arm": COMPARATOR_ARM,
        "candidate_arms": list(CANDIDATE_ARMS),
        "primary_candidate_arms": list(PRIMARY_CANDIDATE_ARMS),
        "exploratory_candidate_arm": EXPLORATORY_CANDIDATE_ARM,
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
        "gate_rule": _base_gate_rule(cfg),
        "integrity_ok": bool(integrity_ok),
        "integrity_status": "VALID" if integrity_ok else "FAILED",
        "problems": problems,
        "extra_artifact_dirs": extra_dirs,
        "runs": runs_out,
        "per_seed": seeds_out,
        "per_seed_deltas": per_seed_deltas_by_arm,
        "contrasts": contrasts,
        "primary_contrasts": primary_contrasts,
        "exploratory_contrast": exploratory_contrast,
        "aggregate": aggregate_out,
        "overall": overall,
        "caveats": list(decision.get("caveats", [])),
        "no_claim": no_claim,
        "multiple_comparison_note": decision.get("multiplicity_note"),
        "capacity_match": cfg.get("capacity_match"),
        "source_manifest": cfg.get("source_manifest"),
        "base_commit": cfg.get("base_commit"),
        "expected_tokens": tokens,
        "workspace": EXPECTED_WORKSPACE,
        "ttl_hours": EXPECTED_TTL_HOURS,
    }
    return summary, problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--artifacts", required=True,
        help="directory containing <arm>_s<seed>/{run.json,eval.json}")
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
        tmp.write_text(
            json.dumps(summary, ensure_ascii=True, indent=2, sort_keys=True)
            + "\n", encoding="utf-8")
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
        "candidate_arms": summary.get("candidate_arms"),
        "integrity_ok": summary["integrity_ok"],
        "integrity_status": summary.get("integrity_status"),
        "problems": problems,
        "overall": summary["overall"],
        "contrasts": {
            arm: {
                "decision": rec["decision"],
                "noninferior": rec["noninferior"],
                "classification": rec["classification"],
                "exploratory": rec["is_exploratory"],
                "mean_delta_nats": rec["mean_delta_nats"],
                "sd_delta_nats": rec["sd_delta_nats"],
                "dz": rec["dz"],
                "per_seed_deltas_nats": rec["per_seed_deltas_nats"],
            }
            for arm, rec in summary.get("contrasts", {}).items()
        },
    }, ensure_ascii=True, indent=2, sort_keys=True))
    return 0 if summary["integrity_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
