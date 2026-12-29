"""Fail-closed Stage 0 aggregation and gate for the Round19 LM-Latent-JEPA
local pilot.

Reads the 9 run artifact directories (3 arms x 3 seeds) produced by
``research/jepa_round19_stage0_runner.py``, validates the frozen config,
slice manifest and seed-scan artifact, and evaluates the pre-registered
gates:

* **S0-G0 integrity** -- 9/9 runs complete 1526 steps / 50,003,968 tokens,
  finite losses, exact configs/params/trunk-hash, per-seed initial trunk hash
  equality across arms, per-seed data-order equality, D0 slice SHA match /
  no fresh-slice overlap, no forbidden seeds, seed scan ok.
* **S0-G1 mechanics/health** (primary ``latent_dyn`` all 3 seeds) -- head
  params == 121,920, trunk == 13,791,401; predicted and target latents
  effective_rank >= 3.0 and energy_fraction >= 0.05; prediction gain >= 0.10;
  CE finite; base final D0 NLL < 6.0 nats.
* **S0-G2 directional signal** -- paired mean delta_D0 = NLL_latent_dyn -
  NLL_base <= -0.005 nats; >= 2/3 per-seed deltas < 0; mean latent_dyn D0
  NLL < mean latent_perm D0 NLL with >= 2/3 paired deltas < 0.

Boundary semantics: ``<=``/``>=`` threshold comparisons allow +1e-12
tolerance in the pass direction; strict per-seed ``< 0`` and base NLL ``< 6.0``
remain strict.

Verdicts: **NO-DATA** on any config/manifest/artifact/G0 integrity failure;
else **PASS** iff S0-G1 and S0-G2 all true; else **NO-GO**.  Exit code is 0
iff ``integrity_ok`` is true (valid PASS or NO-GO), 1 on NO-DATA/config/artifact
problems.  Summary is always written atomically.

Usage:
  python research/jepa_round19_stage0_aggregate.py \
    --artifacts artifacts/jepa_round19_stage0 \
    --config research/jepa_round19_stage0_config.json \
    --out artifacts/jepa_round19_stage0/summary.json
"""
from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research import jepa_round19_stage0_schema as schema  # noqa: E402
from research.build_jepa_lm_slices import (  # noqa: E402
    validate_manifest,
)

AGG_SCHEMA = "atomzero.jepa_round19.aggregate.v1"
TOL = schema.THRESHOLD_FLOAT_TOL
TH = schema.THRESHOLDS
DEFAULT_NO_CLAIM = (
    "Stage 0 local pilot is a screen only (does it justify spending ~$4 on "
    "Stage 1 confirmation?); it is not a capability, release, ASI/RSI or "
    "Terminal-Bench claim.")


def now_utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def sha256_bytes(data: bytes) -> str:
    return schema.sha256_bytes(data)


def sha256_file(path: Path) -> str:
    return schema.sha256_file(path)


def atomic_write_json(path: Path, obj: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(obj, ensure_ascii=True, indent=2, sort_keys=True) + "\n",
        encoding="ascii", newline="\n")
    os.replace(tmp, path)


def _mean(values):
    vals = [float(v) for v in values if schema.finite_number(v)]
    if len(vals) != len(values) or not vals:
        return None
    return math.fsum(vals) / len(vals)


def _sd(values):
    vals = [float(v) for v in values if schema.finite_number(v)]
    if len(vals) != len(values) or len(vals) < 2:
        return None
    return float(statistics.stdev(vals))


def _dz(mean_delta, sd_delta):
    if mean_delta is None or sd_delta is None or sd_delta <= 0:
        return None
    return float(mean_delta / sd_delta)


# Boundary comparison helpers (explicit +1e-12 pass-direction semantics).
def pass_mean_delta_lte_threshold(value) -> bool:
    return (schema.finite_number(value)
            and float(value) <= float(TH["mean_delta_d0_nats"]) + TOL)


def pass_prediction_gain_ge_threshold(value) -> bool:
    return (schema.finite_number(value)
            and float(value) >= float(TH["min_prediction_gain"]) - TOL)


def pass_effective_rank_ge_threshold(value) -> bool:
    return (schema.finite_number(value)
            and float(value) >= float(TH["min_effective_rank"]) - TOL)


def pass_energy_fraction_ge_threshold(value) -> bool:
    return (schema.finite_number(value)
            and float(value) >= float(TH["min_energy_fraction"]) - TOL)


def pass_base_d0_nll_lt_threshold(value) -> bool:
    return (schema.finite_number(value)
            and float(value) < float(TH["base_max_final_d0_nll"]))


def pass_strict_negative(value) -> bool:
    return schema.finite_number(value) and float(value) < 0.0


def _empty_summary(cfg, cfg_path, artifacts, problems) -> dict:
    no_claim = DEFAULT_NO_CLAIM
    if isinstance(cfg, dict):
        if isinstance(cfg.get("no_claim"), str):
            no_claim = cfg["no_claim"]
        elif isinstance(cfg.get("decision"), dict):
            no_claim = str(cfg["decision"].get("no_claim") or no_claim)
    return {
        "schema": AGG_SCHEMA,
        "harness": schema.EXPECTED_HARNESS,
        "round": cfg.get("round") if isinstance(cfg, dict) else None,
        "name": cfg.get("name") if isinstance(cfg, dict) else None,
        "generated_utc": now_utc(),
        "artifacts_dir": str(artifacts),
        "config_path": str(cfg_path) if cfg_path else None,
        "config_sha256": (sha256_file(cfg_path)
                          if cfg_path and Path(cfg_path).is_file() else None),
        "config_validation": {"ok": False, "problems": list(problems)},
        "slice_manifest": {"ok": False, "problems": []},
        "seed_scan": {"ok": False, "problems": []},
        "integrity_ok": False,
        "problems": list(problems),
        "warnings": [],
        "gate_rule": schema.expected_gate_rule(cfg if isinstance(cfg, dict)
                                               else {}),
        "runs": {},
        "seeds": {},
        "per_seed_deltas_d0": [],
        "aggregate": {
            "n_runs_valid": 0,
            "n_runs_expected": schema.EXPECTED_RUNS,
            "n_seeds_valid": 0,
            "mean_base_d0_loss": None,
            "mean_latent_dyn_d0_loss": None,
            "mean_latent_perm_d0_loss": None,
            "mean_delta_d0": None,
            "sd_delta_d0": None,
            "dz_delta_d0": None,
            "n_negative_seed_deltas_d0": 0,
            "mean_delta_d0_vs_perm": None,
            "n_negative_paired_deltas_vs_perm": 0,
            "primary_probe_health": [],
        },
        "gates": {
            "S0_G0": {"pass": False, "conditions": {}},
            "S0_G1": {"pass": False, "conditions": {}},
            "S0_G2": {"pass": False, "conditions": {}},
        },
        "overall": {
            "verdict": "NO-DATA",
            "gate_pass": False,
            "conditions": {"S0_G0": False, "S0_G1": False, "S0_G2": False},
            "no_data_reasons": list(problems),
            "no_go_reasons": [],
            "no_claim": no_claim,
        },
        "no_claim": no_claim,
        "expected_steps": schema.EXPECTED_STEPS,
        "expected_tokens": schema.EXPECTED_TOKENS,
    }


def _validate_slice_manifest_file(path: Path) -> tuple[bool, list[str], dict]:
    problems: list[str] = []
    if not Path(path).is_file():
        return False, [f"slice manifest missing: {path}"], {}
    raw = Path(path).read_bytes()
    file_sha = sha256_bytes(raw)
    if file_sha != schema.EXPECTED_SLICE_MANIFEST_SHA256:
        problems.append(
            f"slice manifest sha256 {file_sha} != pinned "
            f"{schema.EXPECTED_SLICE_MANIFEST_SHA256}")
    try:
        manifest = schema.strict_json_loads(raw, "slices_manifest")
    except ValueError as exc:
        problems.append(str(exc))
        return False, problems, {}
    mproblems = validate_manifest(manifest, require_frozen=True)
    problems.extend(mproblems)
    d0 = (manifest.get("slices") or {}).get(schema.EXPECTED_D0_NAME) \
        if isinstance(manifest, dict) else None
    if not isinstance(d0, dict):
        problems.append("slice manifest missing dev_fineweb")
    else:
        for key, want in (
                ("sha256", schema.EXPECTED_D0_SHA256),
                ("token_start", schema.EXPECTED_D0_TOKEN_START),
                ("token_end_exclusive", schema.EXPECTED_D0_TOKEN_END),
                ("bytes", schema.EXPECTED_D0_BYTES)):
            if d0.get(key) != want:
                problems.append(f"slice manifest dev_fineweb.{key} mismatch")
    # Fresh Stage 1 slices must not overlap training or D0 (already checked
    # by validate_manifest; verify presence of all six fresh-domain pins).
    slices = manifest.get("slices") if isinstance(manifest, dict) else {}
    if isinstance(slices, dict):
        for name in schema.EXPECTED_STAGE1_FRESH_SLICES:
            entry = slices.get(name)
            if not isinstance(entry, dict) or \
                    entry.get("sha256") != \
                    schema.EXPECTED_STAGE1_FRESH_SHAS[name]:
                problems.append(
                    f"slice manifest fresh slice {name} pin mismatch")
    return not problems, problems, manifest


def aggregate(artifacts_dir: str | Path, config_path: str | Path | None = None,
              slice_manifest_path: str | Path | None = None
              ) -> tuple[dict, list[str]]:
    artifacts = Path(artifacts_dir)
    cfg_path = Path(config_path) if config_path is not None else (
        ROOT / schema.EXPECTED_CONFIG_PATH)
    manifest_path = (Path(slice_manifest_path)
                     if slice_manifest_path is not None
                     else ROOT / schema.EXPECTED_SLICE_MANIFEST_PATH)
    problems: list[str] = []
    warnings: list[str] = []
    cfg = None
    raw_bytes = None
    if not cfg_path.is_file():
        problems.append(f"config missing: {cfg_path}")
    else:
        try:
            raw_bytes = cfg_path.read_bytes()
            cfg = schema.strict_json_loads(raw_bytes, "config")
        except (OSError, ValueError) as exc:
            problems.append(f"config unreadable/invalid: {exc}")
    if isinstance(cfg, dict):
        cfg_problems = schema.validate_config(cfg)
        if raw_bytes is not None:
            cfg_problems += schema.frozen_config_problems(cfg, raw_bytes)
        if cfg_problems:
            problems.extend(cfg_problems)
        config_ok = not cfg_problems
    else:
        config_ok = False
        if not problems:
            problems.append("config is not an object")
    if not config_ok:
        summary = _empty_summary(cfg, cfg_path, artifacts, problems)
        return summary, problems

    cfg_sha = sha256_bytes(raw_bytes)
    cfg_lf_sha = schema.lf_normalized_sha256(raw_bytes)
    cfg_canon_sha = schema.canonical_json_sha256(cfg)
    manifest_ok, manifest_problems, manifest = _validate_slice_manifest_file(
        manifest_path)
    problems.extend(manifest_problems)
    manifest_sha = (sha256_file(manifest_path)
                    if manifest_path.is_file() else None)

    # Seed scan artifact (required for G0 no-forbidden-seeds evidence).
    seed_scan_ok = False
    seed_scan_sha = None
    seed_scan = None
    seed_scan_problems: list[str] = []
    seed_scan_path = artifacts / "seed_scan.json"
    if seed_scan_path.is_file():
        seed_scan_sha = sha256_file(seed_scan_path)
        try:
            seed_scan = schema.load_json_strict(seed_scan_path, "seed_scan")
            seed_scan_problems = schema.validate_seed_scan(seed_scan)
        except ValueError as exc:
            seed_scan_problems = [str(exc)]
    else:
        seed_scan_problems = ["seed_scan.json missing"]
    seed_scan_ok = not seed_scan_problems
    problems.extend(f"seed_scan: {p}" for p in seed_scan_problems)

    # Enumerate artifact root entries fail-closed: exact expected runs plus
    # known runner files/directories; any extra entry is a problem.
    run_order = schema.expected_run_order()
    allowed_root = set(run_order) | {
        "runner.log", "status.json", "seed_scan.json", "corpus_meta.json",
        "preflight.json", "slices", "summary.json",
    }
    if not artifacts.is_dir():
        problems.append(f"artifacts directory missing: {artifacts}")
        entries = set()
    else:
        entries = {p.name for p in artifacts.iterdir()}
        extra_entries = sorted(entries - allowed_root)
        if extra_entries:
            problems.append(
                f"unexpected artifact entries: {extra_entries}")
    runs_summary: dict = {}
    records: dict = {}
    run_problems: dict[str, list[str]] = {}
    for run_id in run_order:
        arm = run_id.split("_s", 1)[0]
        seed = int(run_id.rsplit("_s", 1)[1])
        run_dir = artifacts / run_id
        if not run_dir.is_dir():
            p = [f"run directory missing: {run_id}"]
            run_problems[run_id] = p
            runs_summary[run_id] = {
                "valid": False, "problems": p, "arm": arm, "seed": seed,
            }
            continue
        valid, p, rec = schema.validate_run_artifacts(
            run_dir, arm, seed, cfg)
        run_problems[run_id] = p
        if not valid:
            runs_summary[run_id] = {
                "valid": False, "problems": p, "arm": arm, "seed": seed,
            }
            continue
        run = rec["run"]
        ev = rec["eval"]
        d0 = ev["slice_results"][schema.EXPECTED_D0_NAME]
        runs_summary[run_id] = {
            "valid": True,
            "problems": [],
            "arm": arm,
            "seed": seed,
            "run_id": run_id,
            "trainer_jepa_mode": run["trainer_jepa_mode"],
            "trunk_params": run["trunk_params"],
            "head_params": run["head_params"],
            "total_trainable_params": run["total_trainable_params"],
            "step": run["step"],
            "tokens": run["tokens"],
            "eval_loss": run["eval_loss"],
            "e0_loss": run["e0_loss"],
            "final_train_loss": run["final_train_loss"],
            "eval_dev_slice_sha256": run["eval_dev_slice_sha256"],
            "initial_trunk_hash": run["initial_trunk_hash"],
            "final_trunk_hash": run["final_trunk_hash"],
            "payload_initial_trunk_hash":
                run["payload_initial_trunk_hash"],
            "data_order_hash": run["data_order_hash"],
            "sampler_state_sha256": run["sampler_state_sha256"],
            "probe_summary": run["probe_summary"],
            "seed_scan_sha256_match": (
                seed_scan_sha is not None
                and run["seed_scan_sha256"] == seed_scan_sha),
            "checkpoint_sha256": run["checkpoint_sha256"],
            "eval_json_sha256": run["eval_json_sha256"],
        }
        records[run_id] = rec
    all_valid = (len(records) == schema.EXPECTED_RUNS
                 and all(not run_problems[rid] for rid in run_order))
    if not all_valid:
        for rid in run_order:
            for p in run_problems.get(rid, []):
                problems.append(f"{rid}: {p}")
    # Also verify seed_scan hash linkage from run records.
    seed_scan_link_ok = True
    if seed_scan_sha is not None:
        for rid, rec in records.items():
            if rec["run"].get("seed_scan_sha256") != seed_scan_sha:
                seed_scan_link_ok = False
                problems.append(
                    f"{rid}: seed_scan_sha256 != artifact seed_scan.json")
    else:
        seed_scan_link_ok = False
    seed_scan_ok = seed_scan_ok and seed_scan_link_ok

    # Build per-seed metrics if all 9 valid.
    per_seed = []
    gate_conditions: dict[str, bool] = {}
    g1_conditions: dict[str, bool] = {}
    g2_conditions: dict[str, bool] = {}
    seeds_summary: dict = {}
    g0_conditions: dict[str, bool] = {
        "config_valid": config_ok,
        "slice_manifest_valid": manifest_ok,
        "manifest_sha_pin_match": manifest_sha ==
        schema.EXPECTED_SLICE_MANIFEST_SHA256,
        "seed_scan_valid": seed_scan_ok,
        "all_9_runs_valid": all_valid,
    }
    if all_valid:
        # G0 detailed checks.
        steps_ok = all(
            records[rid]["run"]["step"] == schema.EXPECTED_STEPS
            and records[rid]["run"]["tokens"] == schema.EXPECTED_TOKENS
            and records[rid]["eval"]["checkpoint_step"] ==
            schema.EXPECTED_STEPS
            and records[rid]["eval"]["checkpoint_seen"] ==
            schema.EXPECTED_TOKENS
            for rid in run_order)
        finite_ok = all(
            schema.finite_number(records[rid]["run"]["eval_loss"])
            and schema.finite_number(records[rid]["run"]["e0_loss"])
            and schema.finite_number(records[rid]["run"]["final_train_loss"])
            and schema.finite_number(
                records[rid]["eval"]["slice_results"][
                    schema.EXPECTED_D0_NAME]["loss"])
            and schema.finite_number(records[rid]["eval"]["e0"]["loss"])
            for rid in run_order)
        configs_exact = all(
            records[rid]["run"]["model_config"] == schema.P15_MODEL
            and records[rid]["run"]["trainer_flags"] ==
            schema.expected_trainer_flags(arm_of(rid), seed_of(rid))
            and records[rid]["eval"]["checkpoint_config"] ==
            schema.P15_MODEL
            for rid in run_order)
        params_exact = all(
            records[rid]["run"]["trunk_params"] ==
            schema.P15_TRUNK_PARAMS
            and records[rid]["run"]["head_params"] ==
            schema.arm_spec(arm_of(rid))["expected_head_params"]
            and records[rid]["run"]["total_trainable_params"] ==
            schema.arm_spec(arm_of(rid))[
                "expected_total_trainable_params"]
            for rid in run_order)
        hashes_ok = True
        for rid in run_order:
            run = records[rid]["run"]
            ev = records[rid]["eval"]
            if run["final_trunk_hash"] != ev["trunk_state_sha256"]:
                hashes_ok = False
            if run["trunk_state_sha256"] != run["final_trunk_hash"]:
                hashes_ok = False
            if arm_of(rid) != "base":
                if run["payload_final_trunk_hash"] != \
                        run["final_trunk_hash"]:
                    hashes_ok = False
                if run["payload_initial_trunk_hash"] != \
                        run["initial_trunk_hash"]:
                    hashes_ok = False
        init_equal = True
        order_equal = True
        for seed in schema.EXPECTED_SEEDS:
            arms = [schema.run_id_for(a, seed)
                    for a in schema.EXPECTED_ARMS]
            init_hashes = {records[rid]["run"]["initial_trunk_hash"]
                           for rid in arms}
            payload_hashes = {
                records[rid]["run"]["payload_initial_trunk_hash"]
                for rid in arms if arm_of(rid) != "base"}
            if len(init_hashes) != 1:
                init_equal = False
            if len(payload_hashes) != 1 or not payload_hashes.issubset(
                    init_hashes):
                init_equal = False
            order_hashes = {records[rid]["run"]["data_order_hash"]
                            for rid in arms}
            sampler_hashes = {
                records[rid]["run"]["sampler_state_sha256"]
                for rid in arms}
            if len(order_hashes) != 1 or len(sampler_hashes) != 1:
                order_equal = False
        d0_sha_ok = all(
            records[rid]["eval"]["slice_results"][
                schema.EXPECTED_D0_NAME]["sha256"] ==
            schema.EXPECTED_D0_SHA256
            and records[rid]["eval"]["slice_results"][
                schema.EXPECTED_D0_NAME]["verified_sha256"] ==
            schema.EXPECTED_D0_SHA256
            and records[rid]["run"]["eval_dev_slice_sha256"] ==
            schema.EXPECTED_D0_SHA256
            for rid in run_order)
        fresh_not_used = manifest_ok and all(
            records[rid]["eval"]["slices_requested"] ==
            [schema.EXPECTED_D0_NAME]
            and set(records[rid]["eval"]["slice_results"]) ==
            {schema.EXPECTED_D0_NAME}
            and records[rid]["eval"]["fresh_macro"] is None
            and records[rid]["eval"]["fresh_domains"] == {}
            for rid in run_order)
        run_seeds_ok = all(
            seed_of(rid) in schema.EXPECTED_SEEDS
            and not schema.is_forbidden_consumed_seed(seed_of(rid))
            for rid in run_order)
        e0_hashes = {
            records[rid]["eval"]["corpus"]["e0_windows_sha256"]
            for rid in run_order}
        probe_hashes = {
            records[rid]["eval"]["probes"]["window_token_sha256"]
            for rid in run_order if arm_of(rid) != "base"}
        e0_windows_identical = len(e0_hashes) == 1
        probe_windows_identical = len(probe_hashes) == 1
        # Manifest no-overlap check recomputation.
        no_overlap = False
        if manifest_ok:
            slices = manifest.get("slices", {})
            starts = [slices[n]["token_start"] for n in slices]
            d0 = slices[schema.EXPECTED_D0_NAME]
            fresh_min = min(
                slices[n]["token_start"]
                for n in schema.EXPECTED_STAGE1_FRESH_SLICES)
            no_overlap = (
                d0["token_start"] >= schema.EXPECTED_SHARD_TOKENS
                and fresh_min >= schema.EXPECTED_SHARD_TOKENS
                and d0["token_start"] < d0["token_end_exclusive"]
                and len(set(starts)) == len(starts))
        g0_conditions.update({
            "complete_1526_steps_50003968_tokens": steps_ok,
            "all_losses_finite": finite_ok,
            "all_configs_exact": configs_exact,
            "all_params_exact": params_exact,
            "trunk_hashes_valid": hashes_ok,
            "per_seed_initial_trunk_hash_equal": init_equal,
            "per_seed_data_order_equal": order_equal,
            "e0_windows_identical_across_arms": e0_windows_identical,
            "probe_windows_identical_across_arms": probe_windows_identical,
            "d0_slice_sha_match": d0_sha_ok,
            "no_stage0_fresh_slice_overlap": fresh_not_used,
            "manifest_no_overlap_checks": no_overlap,
            "no_forbidden_seeds": bool(
                run_seeds_ok and seed_scan_ok
                and cfg.get("seeds") == list(schema.EXPECTED_SEEDS)),
        })

        # Per-seed metric extraction.
        seed_metrics: dict[int, dict] = {}
        for seed in schema.EXPECTED_SEEDS:
            base_id = schema.run_id_for("base", seed)
            dyn_id = schema.run_id_for("latent_dyn", seed)
            perm_id = schema.run_id_for("latent_perm", seed)
            rec_base = records[base_id]
            rec_dyn = records[dyn_id]
            rec_perm = records[perm_id]
            base_loss = float(rec_base["run"]["eval_loss"])
            dyn_loss = float(rec_dyn["run"]["eval_loss"])
            perm_loss = float(rec_perm["run"]["eval_loss"])
            probe = rec_dyn["eval"]["probes"]
            entry = {
                "seed": int(seed),
                "base_d0_loss": base_loss,
                "latent_dyn_d0_loss": dyn_loss,
                "latent_perm_d0_loss": perm_loss,
                "delta_d0_latent_dyn_minus_base": dyn_loss - base_loss,
                "delta_d0_latent_dyn_minus_perm": dyn_loss - perm_loss,
                "base_e0_loss": float(rec_base["run"]["e0_loss"]),
                "latent_dyn_e0_loss": float(rec_dyn["run"]["e0_loss"]),
                "latent_perm_e0_loss": float(rec_perm["run"]["e0_loss"]),
                "base_final_train_loss":
                    float(rec_base["run"]["final_train_loss"]),
                "latent_dyn_final_train_loss":
                    float(rec_dyn["run"]["final_train_loss"]),
                "latent_perm_final_train_loss":
                    float(rec_perm["run"]["final_train_loss"]),
                "base_trunk_params":
                    rec_base["run"]["trunk_params"],
                "latent_dyn_trunk_params":
                    rec_dyn["run"]["trunk_params"],
                "latent_dyn_head_params":
                    rec_dyn["run"]["head_params"],
                "latent_perm_trunk_params":
                    rec_perm["run"]["trunk_params"],
                "latent_perm_head_params":
                    rec_perm["run"]["head_params"],
                "pred_effective_rank": float(probe["pred_effective_rank"]),
                "pred_energy_fraction": float(probe["pred_energy_fraction"]),
                "pred_mean_cosine": float(probe["pred_mean_cosine"]),
                "target_effective_rank":
                    float(probe["target_effective_rank"]),
                "target_energy_fraction":
                    float(probe["target_energy_fraction"]),
                "target_mean_cosine": float(probe["target_mean_cosine"]),
                "prediction_gain": float(probe["prediction_gain"]),
                "latent_loss_probe": float(probe["latent_loss"]),
                "copy_loss_probe": float(probe["copy_loss"]),
                "probe_valid_transitions": int(probe["valid_transitions"]),
                "e0_windows_sha256":
                    rec_dyn["eval"]["corpus"]["e0_windows_sha256"],
                "probe_window_token_sha256":
                    probe["window_token_sha256"],
            }
            seed_metrics[int(seed)] = entry
            per_seed.append(entry)
            seeds_summary[str(seed)] = entry

        # G1 mechanics/health (primary latent_dyn all 3 seeds).
        g1_conditions = {
            "primary_trunk_params_exact": all(
                seed_metrics[s]["latent_dyn_trunk_params"] ==
                schema.P15_TRUNK_PARAMS
                for s in schema.EXPECTED_SEEDS),
            "primary_head_params_exact": all(
                seed_metrics[s]["latent_dyn_head_params"] ==
                schema.P15_HEAD_PARAMS
                for s in schema.EXPECTED_SEEDS),
            "pred_effective_rank_ge_3": all(
                pass_effective_rank_ge_threshold(
                    seed_metrics[s]["pred_effective_rank"])
                for s in schema.EXPECTED_SEEDS),
            "pred_energy_fraction_ge_0.05": all(
                pass_energy_fraction_ge_threshold(
                    seed_metrics[s]["pred_energy_fraction"])
                for s in schema.EXPECTED_SEEDS),
            "target_effective_rank_ge_3": all(
                pass_effective_rank_ge_threshold(
                    seed_metrics[s]["target_effective_rank"])
                for s in schema.EXPECTED_SEEDS),
            "target_energy_fraction_ge_0.05": all(
                pass_energy_fraction_ge_threshold(
                    seed_metrics[s]["target_energy_fraction"])
                for s in schema.EXPECTED_SEEDS),
            "prediction_gain_ge_0.10": all(
                pass_prediction_gain_ge_threshold(
                    seed_metrics[s]["prediction_gain"])
                for s in schema.EXPECTED_SEEDS),
            "ce_finite": all(
                schema.finite_number(
                    records[rid]["run"]["eval_loss"])
                and schema.finite_number(
                    records[rid]["run"]["e0_loss"])
                and schema.finite_number(
                    records[rid]["run"]["final_train_loss"])
                for rid in run_order),
            "base_final_d0_nll_lt_6.0": all(
                pass_base_d0_nll_lt_threshold(
                    seed_metrics[s]["base_d0_loss"])
                for s in schema.EXPECTED_SEEDS),
        }
        # G2 directional signal.
        deltas = [seed_metrics[s]["delta_d0_latent_dyn_minus_base"]
                  for s in schema.EXPECTED_SEEDS]
        deltas_perm = [
            seed_metrics[s]["delta_d0_latent_dyn_minus_perm"]
            for s in schema.EXPECTED_SEEDS]
        mean_delta = _mean(deltas)
        mean_delta_perm = _mean(deltas_perm)
        mean_base = _mean([seed_metrics[s]["base_d0_loss"]
                           for s in schema.EXPECTED_SEEDS])
        mean_dyn = _mean([seed_metrics[s]["latent_dyn_d0_loss"]
                          for s in schema.EXPECTED_SEEDS])
        mean_perm = _mean([seed_metrics[s]["latent_perm_d0_loss"]
                           for s in schema.EXPECTED_SEEDS])
        n_neg = sum(1 for d in deltas if pass_strict_negative(d))
        n_neg_perm = sum(1 for d in deltas_perm
                         if pass_strict_negative(d))
        g2_conditions = {
            "mean_delta_d0_le_minus_0.005":
                pass_mean_delta_lte_threshold(mean_delta),
            "per_seed_deltas_d0_negative_ge_2":
                n_neg >= int(TH["min_negative_seed_deltas"]),
            "mean_latent_dyn_lt_mean_latent_perm": (
                schema.finite_number(mean_dyn)
                and schema.finite_number(mean_perm)
                and float(mean_dyn) < float(mean_perm)),
            "primary_vs_perm_paired_negative_ge_2":
                n_neg_perm >= int(
                    TH["min_paired_deltas_primary_vs_perm_negative"]),
        }
        aggregate_block = {
            "n_runs_valid": len(records),
            "n_runs_expected": schema.EXPECTED_RUNS,
            "n_seeds_valid": len(schema.EXPECTED_SEEDS),
            "mean_base_d0_loss": mean_base,
            "mean_latent_dyn_d0_loss": mean_dyn,
            "mean_latent_perm_d0_loss": mean_perm,
            "mean_delta_d0": mean_delta,
            "sd_delta_d0": _sd(deltas),
            "dz_delta_d0": _dz(mean_delta, _sd(deltas)),
            "n_negative_seed_deltas_d0": n_neg,
            "mean_delta_d0_vs_perm": mean_delta_perm,
            "n_negative_paired_deltas_vs_perm": n_neg_perm,
            "primary_probe_health": [
                {k: seed_metrics[s][k] for k in (
                    "seed", "pred_effective_rank",
                    "pred_energy_fraction", "target_effective_rank",
                    "target_energy_fraction", "prediction_gain",
                    "latent_loss_probe", "copy_loss_probe",
                    "probe_valid_transitions")}
                for s in schema.EXPECTED_SEEDS],
            "paired_effect_size_note": (
                "Cohen's dz = mean(delta)/sample_sd(delta); None if sd == 0 "
                "or missing"),
        }
    else:
        aggregate_block = {
            "n_runs_valid": len(records),
            "n_runs_expected": schema.EXPECTED_RUNS,
            "n_seeds_valid": 0,
            "mean_base_d0_loss": None,
            "mean_latent_dyn_d0_loss": None,
            "mean_latent_perm_d0_loss": None,
            "mean_delta_d0": None,
            "sd_delta_d0": None,
            "dz_delta_d0": None,
            "n_negative_seed_deltas_d0": 0,
            "mean_delta_d0_vs_perm": None,
            "n_negative_paired_deltas_vs_perm": 0,
            "primary_probe_health": [],
        }
        # All detailed conditions false when data is incomplete.
        g1_conditions = {
            "primary_trunk_params_exact": False,
            "primary_head_params_exact": False,
            "pred_effective_rank_ge_3": False,
            "pred_energy_fraction_ge_0.05": False,
            "target_effective_rank_ge_3": False,
            "target_energy_fraction_ge_0.05": False,
            "prediction_gain_ge_0.10": False,
            "ce_finite": False,
            "base_final_d0_nll_lt_6.0": False,
        }
        g2_conditions = {
            "mean_delta_d0_le_minus_0.005": False,
            "per_seed_deltas_d0_negative_ge_2": False,
            "mean_latent_dyn_lt_mean_latent_perm": False,
            "primary_vs_perm_paired_negative_ge_2": False,
        }

    g0_pass = all(g0_conditions.values()) and config_ok and manifest_ok
    g1_pass = bool(g0_pass and all(g1_conditions.values()))
    g2_pass = bool(g0_pass and all(g2_conditions.values()))
    integrity_problems: list[str] = []
    if not config_ok:
        integrity_problems.append("config validation failed")
    if not manifest_ok:
        integrity_problems.append("slice manifest validation failed")
    if not all_valid:
        integrity_problems.append(
            f"only {len(records)}/{schema.EXPECTED_RUNS} runs valid")
    for cond, val in g0_conditions.items():
        if not val and cond not in (
                "all_9_runs_valid", "config_valid",
                "slice_manifest_valid"):
            integrity_problems.append(f"S0-G0 condition false: {cond}")
    integrity_ok = not problems and g0_pass
    if integrity_ok:
        verdict = "PASS" if (g1_pass and g2_pass) else "NO-GO"
    else:
        verdict = "NO-DATA"
    no_data_reasons = list(problems) if not integrity_ok else []
    if not integrity_ok and not no_data_reasons:
        no_data_reasons = integrity_problems or ["S0-G0 integrity failed"]
    no_go_reasons = []
    if verdict == "NO-GO":
        for cond, val in g1_conditions.items():
            if not val:
                no_go_reasons.append(f"S0-G1 false: {cond}")
        for cond, val in g2_conditions.items():
            if not val:
                no_go_reasons.append(f"S0-G2 false: {cond}")
    summary = {
        "schema": AGG_SCHEMA,
        "harness": schema.EXPECTED_HARNESS,
        "round": schema.EXPECTED_ROUND,
        "name": schema.EXPECTED_NAME,
        "stage": schema.EXPECTED_STAGE,
        "generated_utc": now_utc(),
        "artifacts_dir": str(artifacts),
        "config_path": str(cfg_path),
        "config_sha256": sha256_file(cfg_path),
        "config_sha256_lf": cfg_lf_sha,
        "config_canonical_sha256": cfg_canon_sha,
        "config_validation": {"ok": config_ok, "problems": []},
        "slice_manifest_path": str(manifest_path),
        "slice_manifest_sha256": manifest_sha,
        "slice_manifest": {"ok": manifest_ok,
                           "problems": manifest_problems},
        "seed_scan": {
            "ok": seed_scan_ok,
            "sha256": seed_scan_sha,
            "problems": seed_scan_problems,
            "forbidden_hit_count": len(
                (seed_scan or {}).get("forbidden_hits", []))
            if isinstance(seed_scan, dict) else None,
        },
        "integrity_ok": bool(integrity_ok),
        "problems": list(problems),
        "warnings": list(warnings),
        "gate_rule": schema.expected_gate_rule(cfg),
        "runs": runs_summary,
        "seeds": seeds_summary,
        "per_seed_deltas_d0": per_seed,
        "aggregate": aggregate_block,
        "gates": {
            "S0_G0": {"pass": bool(g0_pass),
                      "conditions": g0_conditions},
            "S0_G1": {"pass": bool(g1_pass),
                      "conditions": g1_conditions},
            "S0_G2": {"pass": bool(g2_pass),
                      "conditions": g2_conditions},
        },
        "overall": {
            "verdict": verdict,
            "gate_pass": verdict == "PASS",
            "conditions": {
                "S0_G0": bool(g0_pass),
                "S0_G1": bool(g1_pass),
                "S0_G2": bool(g2_pass),
            },
            "no_data_reasons": no_data_reasons,
            "no_go_reasons": no_go_reasons,
            "no_claim": cfg.get("no_claim", DEFAULT_NO_CLAIM),
        },
        "no_claim": cfg.get("no_claim", DEFAULT_NO_CLAIM),
        "expected_steps": schema.EXPECTED_STEPS,
        "expected_tokens": schema.EXPECTED_TOKENS,
    }
    return summary, (problems if not integrity_ok else [])


def arm_of(run_id: str) -> str:
    return run_id.split("_s", 1)[0]


def seed_of(run_id: str) -> int:
    return int(run_id.rsplit("_s", 1)[1])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--artifacts",
                    default="artifacts/jepa_round19_stage0")
    ap.add_argument("--config",
                    default=str(ROOT / schema.EXPECTED_CONFIG_PATH))
    ap.add_argument("--slice-manifest",
                    default=str(ROOT / schema.EXPECTED_SLICE_MANIFEST_PATH))
    ap.add_argument("--out", default="")
    args = ap.parse_args(argv)
    artifacts = Path(args.artifacts)
    if not artifacts.is_absolute():
        artifacts = (Path.cwd() / artifacts).resolve()
    summary, problems = aggregate(
        artifacts, args.config, args.slice_manifest)
    out = Path(args.out) if args.out else artifacts / "summary.json"
    atomic_write_json(out, summary)
    print(json.dumps(summary, ensure_ascii=True, indent=2,
                     sort_keys=True), flush=True)
    return 0 if summary.get("integrity_ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
