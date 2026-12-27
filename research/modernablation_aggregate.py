"""Local aggregation and pre-registered gate for the modern block component
ablation screen.

Reads per-arm ``artifacts/<arm>/{run.json,eval.json}`` produced by
``research/modernablation_runner.py``, validates them fail-closed through
``research/modernablation_schema.py`` (exact params/capacity match, frozen
CLI commands, checkpoint config subset, pinned corpus provenance), computes
per-arm deltas against the frozen dense63m baseline (seed 20261226, eval loss
3.3584678508341312), and computes the pre-registered leave-one-out contrasts
against the ``modern_full`` control arm.

Usage:
  python research/modernablation_aggregate.py \
    --artifacts DIR --out SUMMARY.json [--config CONFIG.json]
"""
from __future__ import annotations

import argparse
import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path

try:
    from research.modernablation_schema import (
        BASELINE_LOSS,
        EXPECTED_ARMS,
        EXPECTED_RETENTION_MARGIN_NATS,
        EXPECTED_SEED,
        EXPECTED_THRESHOLD_NATS,
        HAVE_ARM,
        LEAVE_ONE_OUT_ARMS,
        THRESHOLD_FLOAT_TOLERANCE_NATS,
        finite_number,
        load_config_file,
        sha256_file,
        validate_config,
        validate_run_artifacts,
    )
except ImportError:  # pragma: no cover - direct script execution
    from modernablation_schema import (  # type: ignore
        BASELINE_LOSS,
        EXPECTED_ARMS,
        EXPECTED_RETENTION_MARGIN_NATS,
        EXPECTED_SEED,
        EXPECTED_THRESHOLD_NATS,
        HAVE_ARM,
        LEAVE_ONE_OUT_ARMS,
        THRESHOLD_FLOAT_TOLERANCE_NATS,
        finite_number,
        load_config_file,
        sha256_file,
        validate_config,
        validate_run_artifacts,
    )

HARNESS_NAME = "modern_block_ablation"
CONFIG_FILENAME = "modernablation_config.json"
DEFAULT_NO_CLAIM = (
    "Screening only: single-seed 63M component ablation of the confirmed "
    "modern block. Not a release, capability, ASI/RSI or Terminal-Bench claim."
)


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _file_sha256_or_none(path: Path | None) -> str | None:
    return sha256_file(path) if path and path.is_file() else None


def _empty_summary(cfg, cfg_path, artifacts, problems) -> dict:
    no_claim = DEFAULT_NO_CLAIM
    if isinstance(cfg, dict) and isinstance(cfg.get("decision"), dict):
        no_claim = str(cfg["decision"].get("no_claim") or DEFAULT_NO_CLAIM)
    return {
        "schema_version": 1,
        "harness": HARNESS_NAME,
        "round": cfg.get("round") if isinstance(cfg, dict) else None,
        "phase": cfg.get("phase") if isinstance(cfg, dict) else None,
        "name": cfg.get("name") if isinstance(cfg, dict) else None,
        "seed": cfg.get("seed") if isinstance(cfg, dict) else None,
        "generated_utc": now_utc(),
        "artifacts_dir": str(artifacts),
        "config_path": str(cfg_path) if cfg_path else None,
        "config_sha256": _file_sha256_or_none(cfg_path),
        "config_valid": False,
        "integrity_ok": False,
        "problems": list(problems),
        "baseline": {
            "eval_loss": None,
            "source": "config",
            "provenance": (cfg or {}).get("baseline", {}).get("source")
            if isinstance(cfg, dict) else None,
            "reconstruction_caveat": (
                (cfg or {}).get("baseline", {}).get("reconstruction_caveat")
                if isinstance(cfg, dict) else None),
            "mismatch_with_config": False,
        },
        "threshold_nats": EXPECTED_THRESHOLD_NATS,
        "retention_margin_nats": EXPECTED_RETENTION_MARGIN_NATS,
        "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOLERANCE_NATS,
        "overall": {
            "verdict": "NO-DATA",
            "wins": [],
            "fails": [],
            "no_data": [],
            "extra_artifact_arms": [],
            "modern_control_pass": False,
            "retention_candidate_arms": [],
        },
        "arms": {},
        "modern_contrasts": {
            "modern_control_arm": HAVE_ARM,
            "modern_full_valid": False,
            "modern_full_eval_loss": None,
            "retention_margin_nats": EXPECTED_RETENTION_MARGIN_NATS,
            "comparisons": {},
        },
        "multiple_comparison_note": (
            (cfg or {}).get("decision", {}).get("multiple_comparison_note")
            if isinstance(cfg, dict) else None),
        "caveats": ["Configuration failed validation; verdict is fail-closed NO-DATA."],
        "no_claim": no_claim,
    }


def aggregate(
    artifacts_dir: str | Path,
    baseline_loss: float | None = None,
    config_path: str | Path | None = None,
) -> tuple[dict, list[str]]:
    """Aggregate arm artifacts and return ``(summary, problems)``."""
    artifacts = Path(artifacts_dir)
    if config_path is None:
        candidate = Path(__file__).resolve().parent / CONFIG_FILENAME
        cfg_path = candidate if candidate.is_file() else None
    else:
        cfg_path = Path(config_path)

    cfg, cfg_err = load_config_file(cfg_path) if cfg_path else (
        None, "config path missing")
    config_problems: list[str] = []
    if cfg_err:
        config_problems.append(cfg_err)
    elif cfg is None:
        config_problems.append("config unavailable")
    else:
        config_problems.extend(validate_config(cfg))
    if config_problems:
        return (_empty_summary(cfg, cfg_path, artifacts, config_problems),
                list(config_problems))

    problems: list[str] = []
    cfg_baseline = float(cfg["baseline"]["eval_loss"])
    threshold = float(cfg["decision"]["threshold_nats"])
    margin = float(cfg["decision"]["retention_margin_nats"])
    resolved_baseline = cfg_baseline
    baseline_source = "config"
    baseline_mismatch = False
    if baseline_loss is not None:
        resolved_baseline = float(baseline_loss)
        baseline_source = "cli"
        if not finite_number(resolved_baseline) or resolved_baseline <= 0:
            problems.append(f"invalid baseline loss {resolved_baseline!r}")
            resolved_baseline = cfg_baseline
            baseline_source = "config"
        elif abs(resolved_baseline - cfg_baseline) > 1e-9:
            baseline_mismatch = True
            problems.append(
                f"baseline mismatch: --baseline-loss {resolved_baseline!r} "
                f"differs from config baseline {cfg_baseline!r}")

    if not artifacts.is_dir():
        problems.append(f"artifacts directory not found: {artifacts}")

    arms_out: dict[str, dict] = {}
    for arm_name in cfg["run_order"]:
        arm_problems: list[str] = []
        rec = validate_run_artifacts(cfg, arm_name, artifacts / arm_name)
        arm_problems.extend(rec["problems"])
        eval_loss = rec.get("eval_loss")
        delta = None
        status = "NO-DATA"
        win = False
        if not arm_problems and eval_loss is not None:
            delta = float(eval_loss) - resolved_baseline
            win = float(eval_loss) <= (
                resolved_baseline - threshold
                + THRESHOLD_FLOAT_TOLERANCE_NATS)
            status = "PASS" if win else "FAIL"
        problems.extend(arm_problems)
        arms_out[arm_name] = {
            "status": status,
            "win": win,
            "valid": rec["valid"],
            "family": cfg["arms"][arm_name].get("family"),
            "role": cfg["arms"][arm_name].get("role"),
            "dropped_component": cfg["arms"][arm_name].get(
                "dropped_component"),
            "final_eval_loss": eval_loss,
            "delta_vs_baseline_nats": delta,
            "threshold_nats": threshold,
            "params": rec.get("params"),
            "params_expected": rec.get("params_expected"),
            "params_match": rec.get("params_match"),
            "capacity_matched": rec.get("capacity_matched"),
            "param_delta_vs_baseline_pct": cfg["arms"][arm_name].get(
                "param_delta_vs_baseline_pct"),
            "cli_args": rec.get("cli_args"),
            "architecture_config_expected": cfg["arms"][arm_name].get(
                "expected_config_subset"),
            "architecture_config": rec.get("architecture_config"),
            "config_matches_expected": rec.get("config_matches_expected"),
            "source_commit": rec.get("source_commit"),
            "train_wall_seconds": rec.get("train_wall_seconds"),
            "tok_s": rec.get("tok_s"),
            "corpus_sha256": rec.get("corpus_sha256"),
            "run_json_sha256": rec.get("run_json_sha256"),
            "eval_json_sha256": rec.get("eval_json_sha256"),
            "ppl": rec.get("ppl"),
            "bpb": rec.get("bpb"),
            "eval": rec.get("eval_entry"),
            "problems": arm_problems,
        }

    extra_arms = []
    if artifacts.is_dir():
        known = set(EXPECTED_ARMS)
        for child in sorted(artifacts.iterdir()):
            if child.is_dir() and child.name not in known and (
                    (child / "run.json").exists()
                    or (child / "eval.json").exists()):
                extra_arms.append(child.name)

    modern_rec = arms_out.get(HAVE_ARM)
    modern_valid = bool(modern_rec and modern_rec["valid"]
                        and modern_rec["final_eval_loss"] is not None)
    modern_loss = (modern_rec["final_eval_loss"]
                   if modern_valid else None)

    comparisons: dict[str, dict] = {}
    retention_candidates: list[str] = []
    for arm_name in LEAVE_ONE_OUT_ARMS:
        rec = arms_out[arm_name]
        arm_valid = bool(rec["valid"] and rec["final_eval_loss"] is not None)
        comp = {
            "arm": arm_name,
            "dropped_component": rec["dropped_component"],
            "status": rec["status"],
            "eval_loss": rec["final_eval_loss"],
            "modern_full_eval_loss": modern_loss,
            "drop_cost_nats": None,
            "beats_dense_gate": bool(rec["status"] == "PASS"),
            "retains_modern_gain_within_margin": None,
            "component_hurts_beyond_margin": None,
            "valid": bool(arm_valid and modern_valid),
        }
        if arm_valid and modern_valid:
            drop_cost = float(rec["final_eval_loss"]) - float(modern_loss)
            beats_gate = rec["status"] == "PASS"
            retains = bool(
                beats_gate
                and drop_cost <= margin + THRESHOLD_FLOAT_TOLERANCE_NATS)
            comp["drop_cost_nats"] = drop_cost
            comp["retains_modern_gain_within_margin"] = retains
            comp["component_hurts_beyond_margin"] = bool(
                drop_cost > margin + THRESHOLD_FLOAT_TOLERANCE_NATS)
            if retains:
                retention_candidates.append(arm_name)
        comparisons[arm_name] = comp

    wins = [name for name, rec in arms_out.items()
            if rec["status"] == "PASS"]
    fails = [name for name, rec in arms_out.items()
             if rec["status"] == "FAIL"]
    no_data = [name for name, rec in arms_out.items()
               if rec["status"] == "NO-DATA"]
    if no_data:
        verdict = "INCOMPLETE"
    elif wins:
        verdict = "ARMS_WIN"
    else:
        verdict = "NO_WIN"

    summary = {
        "schema_version": 1,
        "harness": HARNESS_NAME,
        "round": cfg.get("round"),
        "phase": cfg.get("phase"),
        "name": cfg.get("name"),
        "seed": cfg.get("seed", EXPECTED_SEED),
        "generated_utc": now_utc(),
        "artifacts_dir": str(artifacts),
        "config_path": str(cfg_path) if cfg_path else None,
        "config_sha256": _file_sha256_or_none(cfg_path),
        "config_valid": True,
        "integrity_ok": not problems,
        "problems": problems,
        "baseline": {
            "eval_loss": resolved_baseline,
            "source": baseline_source,
            "config_eval_loss": cfg_baseline,
            "mismatch_with_config": baseline_mismatch,
            "provenance": cfg.get("baseline", {}).get("source"),
            "reconstruction_caveat": cfg.get("baseline", {}).get(
                "reconstruction_caveat"),
        },
        "threshold_nats": threshold,
        "retention_margin_nats": margin,
        "threshold_float_tolerance_nats": THRESHOLD_FLOAT_TOLERANCE_NATS,
        "overall": {
            "verdict": verdict,
            "wins": wins,
            "fails": fails,
            "no_data": no_data,
            "extra_artifact_arms": extra_arms,
            "modern_control_pass": bool(
                modern_rec and modern_rec["status"] == "PASS"),
            "retention_candidate_arms": retention_candidates,
        },
        "arms": arms_out,
        "modern_contrasts": {
            "modern_control_arm": HAVE_ARM,
            "modern_full_valid": modern_valid,
            "modern_full_eval_loss": modern_loss,
            "retention_margin_nats": margin,
            "comparisons": comparisons,
        },
        "multiple_comparison_note": cfg.get("decision", {}).get(
            "multiple_comparison_note"),
        "caveats": cfg.get("decision", {}).get("caveats") or [],
        "no_claim": cfg.get("decision", {}).get("no_claim"),
    }
    return summary, problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--artifacts", required=True,
                    help="directory containing <arm>/{run.json,eval.json}")
    ap.add_argument("--out", required=True, help="summary JSON output path")
    ap.add_argument("--baseline-loss", type=float, default=None,
                    help="override baseline eval loss (defaults to config)")
    ap.add_argument("--config", default=None,
                    help="ablation config JSON (defaults to sibling config)")
    args = ap.parse_args()

    summary, problems = aggregate(
        args.artifacts,
        baseline_loss=args.baseline_loss,
        config_path=args.config,
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".tmp")
    tmp.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    os.replace(tmp, out)
    print(json.dumps({
        "out": str(out),
        "integrity_ok": summary["integrity_ok"],
        "problems": problems,
        "overall": summary["overall"],
        "baseline": summary["baseline"],
        "modern_contrasts": summary["modern_contrasts"],
        "arms": {
            name: {
                "status": rec["status"],
                "final_eval_loss": rec["final_eval_loss"],
                "delta_vs_baseline_nats": rec["delta_vs_baseline_nats"],
                "params": rec["params"],
                "tok_s": rec["tok_s"],
            }
            for name, rec in summary["arms"].items()
        },
    }, indent=2, sort_keys=True))
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
