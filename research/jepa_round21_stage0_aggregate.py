"""Fail-closed Stage 0 aggregation and gate for the Round21 LC-BLJ local pilot.

Reads the 12 run artifact directories (4 arms x 3 seeds) produced by
``research/jepa_round21_stage0_runner.py``, validates the frozen config,
slice manifest and seed-scan artifact, and evaluates the pre-registered
gates:

* **G0 integrity** -- 12/12 runs complete 1526 steps / 50,003,968 tokens,
  finite losses, exact configs/params (trunk 13,791,401; base 0 head/0 EMA;
  blj_only 53,888 trainable head + 24,768 frozen EMA = 13,845,289 total /
  78,656 extra; lc_dyn/lc_perm 78,848 trainable LC head incl 24,960 decoder
  + 24,768 frozen EMA = 13,870,249 total / 103,616 extra), per-seed initial
  trunk hash equality across all 4 arms, per-seed data-order equality,
  fresh-slice SHA match, E0/probe window hashes, seed scan ok/no forbidden
  seeds, no reserved R19/R20 slice scoring, checkpoint hashes.
* **G1 mechanics/health** (primary ``lc_dyn`` all 3 seeds) -- block
  predicted/target latents effective_rank >= 5.0, energy_fraction >= 0.05,
  mean_cosine <= 0.95; block prediction gain over copy baseline >= 0.10;
  decoder truthful bag CE <= 8.0 nats and strictly < row-permuted-target
  decoder CE; trunk hidden-rank preservation on fixed first-8 E0 probe batch
  and fresh slice (primary effective_rank >= 0.75 * base effective_rank per
  seed; primary energy_fraction >= 0.85); CE finite; base fresh NLL < 6.0.
* **G2 directional signal** -- paired mean delta_fresh = NLL_lc_dyn -
  NLL_base <= -0.005 nats; >= 2/3 per-seed deltas < 0; mean lc_dyn fresh
  NLL < mean lc_perm fresh NLL with >= 2/3 paired deltas < 0; mean lc_dyn
  fresh NLL < mean blj_only fresh NLL with >= 2/3 paired deltas < 0.

Boundary semantics: ``<=``/``>=`` threshold comparisons allow +1e-12
tolerance in the pass direction; decoder truthful+1e-12 < permuted and
strict per-seed ``< 0``, mean comparisons ``<`` and base fresh NLL ``< 6.0``
remain strict.

Verdicts: **NO-DATA** on any config/manifest/artifact/G0 integrity failure;
else **PASS** iff G1 and G2 all true; else **NO-GO**.  Exit code is 0 iff
``integrity_ok`` is true (valid PASS or NO-GO), 1 on NO-DATA/config/artifact
problems.  Summary is always written atomically.

Usage:
  python research/jepa_round21_stage0_aggregate.py \
    --artifacts artifacts/jepa_round21_stage0 \
    --config research/jepa_round21_stage0_config.json \
    --out artifacts/jepa_round21_stage0/summary.json
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research import jepa_round21_stage0_schema as schema  # noqa: E402
from research.build_jepa_r21_slices import (  # noqa: E402
    validate_manifest,
    validate_r21_slice_ranges,
)
from research.build_jepa_lm_slices import validate_manifest as \
    validate_r19_manifest  # noqa: E402
from research.build_jepa_blocklatent_slices import validate_manifest as \
    validate_r20_manifest  # noqa: E402

AGG_SCHEMA = "atomzero.jepa_round21.aggregate.v1"
TOL = schema.THRESHOLD_FLOAT_TOL
TH = schema.THRESHOLDS
DEFAULT_NO_CLAIM = (
    "Stage 0 local pilot is a screen only; it is not a capability, release, "
    "ASI/RSI or Terminal-Bench claim.")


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


def _t_ci95(values):
    """Non-gating two-sided 95% t-CI (df = n-1; n=3 tcrit 4.30265)."""
    vals = [float(v) for v in values if schema.finite_number(v)]
    if len(vals) != len(values) or len(vals) < 2:
        return None
    mean = math.fsum(vals) / len(vals)
    sd = statistics.stdev(vals)
    tcrit = {2: 4.302652729911275, 63: 1.9983405493711575}.get(
        len(vals) - 1, 1.96)
    half = tcrit * sd / math.sqrt(len(vals))
    return {
        "n": len(vals), "mean": mean, "sd": sd, "t_crit": tcrit,
        "low": mean - half, "high": mean + half,
    }


def _window_delta_stats(a, b, *, rng_seed: int = 0) -> dict:
    """Non-gating paired per-window NLL delta diagnostics with deterministic
    bootstrap CI over 500 resamples (pure-stdlib)."""
    if not isinstance(a, list) or not isinstance(b, list) or \
            not a or len(a) != len(b):
        return {"ok": False, "n_windows": 0, "mean_delta": None,
                "sd_delta": None, "bootstrap_ci95_low": None,
                "bootstrap_ci95_high": None, "n_negative": None}
    deltas = []
    for x, y in zip(a, b):
        if not schema.finite_number(x) or not schema.finite_number(y):
            return {"ok": False, "n_windows": 0, "mean_delta": None,
                    "sd_delta": None, "bootstrap_ci95_low": None,
                    "bootstrap_ci95_high": None, "n_negative": None}
        deltas.append(float(x) - float(y))
    n = len(deltas)
    mean = math.fsum(deltas) / n
    sd = statistics.stdev(deltas) if n > 1 else None
    rng = random.Random(int(rng_seed))
    boots = []
    for _ in range(500):
        s = 0.0
        for _ in range(n):
            s += deltas[rng.randrange(n)]
        boots.append(s / n)
    boots.sort()
    lo = boots[int(0.025 * len(boots))]
    hi = boots[min(len(boots) - 1, int(0.975 * len(boots)))]
    return {
        "ok": True,
        "n_windows": n,
        "mean_delta": mean,
        "sd_delta": sd,
        "bootstrap_ci95_low": lo,
        "bootstrap_ci95_high": hi,
        "n_negative": sum(1 for d in deltas if d < 0.0),
        "bootstrap_resamples": 500,
        "bootstrap_rng_seed": int(rng_seed),
        "note": "non-gating diagnostic",
    }


# Boundary comparison helpers (+1e-12 pass-direction semantics).
def pass_mean_delta_lte_threshold(value) -> bool:
    return (schema.finite_number(value)
            and float(value) <= float(TH["mean_delta_fresh_nats"]) + TOL)


def pass_block_effective_rank_ge_threshold(value) -> bool:
    return (schema.finite_number(value)
            and float(value) >= float(TH["min_block_effective_rank"]) - TOL)


def pass_energy_fraction_ge_threshold(value) -> bool:
    return (schema.finite_number(value)
            and float(value) >= float(TH["min_energy_fraction"]) - TOL)


def pass_mean_cosine_le_threshold(value) -> bool:
    return (schema.finite_number(value)
            and float(value) <= float(TH["max_mean_cosine"]) + TOL)


def pass_prediction_gain_ge_threshold(value) -> bool:
    return (schema.finite_number(value)
            and float(value) >= float(TH["min_prediction_gain"]) - TOL)


def pass_hidden_rank_ratio_ge_threshold(primary, base) -> bool:
    if not schema.finite_number(primary) or not schema.finite_number(base):
        return False
    if float(base) <= 0.0:
        return False
    ratio = float(primary) / float(base)
    return ratio >= float(TH["min_hidden_rank_ratio"]) - TOL


def pass_hidden_energy_fraction_ge_threshold(value) -> bool:
    return (schema.finite_number(value)
            and float(value) >=
            float(TH["min_hidden_energy_fraction"]) - TOL)


def pass_base_fresh_nll_lt_threshold(value) -> bool:
    return (schema.finite_number(value)
            and float(value) < float(TH["base_max_final_fresh_nll"]))


def pass_decoder_ce_le_threshold(value) -> bool:
    return (schema.finite_number(value)
            and float(value) <=
            float(TH["max_decoder_ce_truthful"]) + TOL)


def pass_decoder_lt_permuted(truthful, permuted) -> bool:
    return (schema.finite_number(truthful)
            and schema.finite_number(permuted)
            and float(truthful) + TOL < float(permuted))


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
        "per_seed_deltas_fresh": [],
        "aggregate": {
            "n_runs_valid": 0,
            "n_runs_expected": schema.EXPECTED_RUNS,
            "n_seeds_valid": 0,
            "mean_base_fresh_loss": None,
            "mean_blj_only_fresh_loss": None,
            "mean_lc_dyn_fresh_loss": None,
            "mean_lc_perm_fresh_loss": None,
            "mean_delta_fresh": None,
            "sd_delta_fresh": None,
            "dz_delta_fresh": None,
            "ci95_delta_fresh_t": None,
            "n_negative_seed_deltas_fresh": 0,
            "mean_delta_fresh_vs_perm": None,
            "n_negative_paired_deltas_vs_perm": 0,
            "mean_delta_fresh_vs_blj_only": None,
            "n_negative_paired_deltas_vs_blj_only": 0,
            "ci95_delta_fresh_vs_blj_only_t": None,
            "ci95_delta_fresh_vs_perm_t": None,
            "primary_probe_health": [],
            "primary_fresh_probe_health": [],
            "decoder_health": [],
            "fresh_decoder_health": [],
            "hidden_rank_health": [],
            "per_window_diagnostics": [],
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


def _validate_slice_manifest_file(path: Path,
                                  r19_path: Path | None = None,
                                  r20_path: Path | None = None
                                  ) -> tuple[bool, list[str], dict]:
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
    problems.extend(validate_manifest(manifest, require_frozen=True))
    entry = (manifest.get("slices") or {}).get(schema.EXPECTED_SLICE_NAME) \
        if isinstance(manifest, dict) else None
    if not isinstance(entry, dict):
        problems.append("slice manifest missing dev_fineweb_r21")
    else:
        for key, want in (
                ("sha256", schema.EXPECTED_SLICE_SHA256),
                ("token_start", schema.EXPECTED_SLICE_TOKEN_START),
                ("token_end_exclusive", schema.EXPECTED_SLICE_TOKEN_END),
                ("byte_start", schema.EXPECTED_SLICE_BYTE_START),
                ("byte_end_inclusive", schema.EXPECTED_SLICE_BYTE_END),
                ("bytes", schema.EXPECTED_SLICE_BYTES),
                ("prefix_sha256", schema.EXPECTED_SLICE_PREFIX_SHA256),
                ("decoded_min_id", schema.EXPECTED_SLICE_DECODED_MIN_ID),
                ("decoded_max_id", schema.EXPECTED_SLICE_DECODED_MAX_ID),
                ("decoded_prefix", schema.EXPECTED_SLICE_DECODED_PREFIX)):
            if entry.get(key) != want:
                problems.append(
                    f"slice manifest dev_fineweb_r21.{key} mismatch")
        problems.extend(validate_r21_slice_ranges(entry))
    if r19_path is not None:
        if not Path(r19_path).is_file():
            problems.append(f"R19 reference manifest missing: {r19_path}")
        else:
            r19_raw = Path(r19_path).read_bytes()
            r19_sha = sha256_bytes(r19_raw)
            if r19_sha != schema.EXPECTED_R19_MANIFEST_SHA256:
                problems.append(
                    f"R19 reference manifest sha256 {r19_sha} != pinned "
                    f"{schema.EXPECTED_R19_MANIFEST_SHA256}")
            else:
                try:
                    r19_manifest = schema.strict_json_loads(
                        r19_raw, "r19_slices_manifest")
                    problems.extend(validate_r19_manifest(
                        r19_manifest, require_frozen=True))
                except ValueError as exc:
                    problems.append(str(exc))
    if r20_path is not None:
        if not Path(r20_path).is_file():
            problems.append(f"R20 reference manifest missing: {r20_path}")
        else:
            r20_raw = Path(r20_path).read_bytes()
            r20_sha = sha256_bytes(r20_raw)
            if r20_sha != schema.EXPECTED_R20_MANIFEST_SHA256:
                problems.append(
                    f"R20 reference manifest sha256 {r20_sha} != pinned "
                    f"{schema.EXPECTED_R20_MANIFEST_SHA256}")
            else:
                try:
                    r20_manifest = schema.strict_json_loads(
                        r20_raw, "r20_slices_manifest")
                    problems.extend(validate_r20_manifest(
                        r20_manifest, require_frozen=True))
                except ValueError as exc:
                    problems.append(str(exc))
    ref = manifest.get("r19_reference") if isinstance(manifest, dict) \
        else None
    if not isinstance(ref, dict):
        problems.append("slice manifest r19_reference missing")
    else:
        reserved = ref.get("reserved_slices")
        if not isinstance(reserved, list) or \
                {e.get("name") for e in reserved if isinstance(e, dict)} != \
                set(schema.EXPECTED_RESERVED_R19_SLICES):
            problems.append("slice manifest reserved R19 slices mismatch")
        for e in reserved if isinstance(reserved, list) else []:
            if isinstance(e, dict) and e.get("name") in \
                    schema.EXPECTED_RESERVED_R19_SHAS:
                if e.get("sha256") != \
                        schema.EXPECTED_RESERVED_R19_SHAS[e["name"]]:
                    problems.append(
                        f"slice manifest reserved {e.get('name')} sha "
                        "mismatch")
    ref20 = manifest.get("r20_reference") if isinstance(manifest, dict) \
        else None
    if not isinstance(ref20, dict):
        problems.append("slice manifest r20_reference missing")
    else:
        if ref20.get("sha256") != schema.EXPECTED_R20_MANIFEST_SHA256:
            problems.append("slice manifest r20_reference.sha256 mismatch")
        r20_slice = ref20.get("slice") or {}
        if not isinstance(r20_slice, dict) or \
                r20_slice.get("sha256") != \
                schema.EXPECTED_R20_SLICE_SHA256:
            problems.append("slice manifest r20_reference.slice mismatch")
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
    r19_manifest_path = ROOT / schema.EXPECTED_R19_MANIFEST_PATH
    r20_manifest_path = ROOT / schema.EXPECTED_R20_MANIFEST_PATH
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
        manifest_path, r19_manifest_path, r20_manifest_path)
    problems.extend(manifest_problems)
    manifest_sha = (sha256_file(manifest_path)
                    if manifest_path.is_file() else None)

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
        arm = arm_of(run_id)
        seed = seed_of(run_id)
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
        dev = ev["slice_results"][schema.EXPECTED_SLICE_NAME]
        runs_summary[run_id] = {
            "valid": True,
            "problems": [],
            "arm": arm,
            "seed": seed,
            "run_id": run_id,
            "trainer_jepa_mode": run["trainer_jepa_mode"],
            "trunk_params": run["trunk_params"],
            "head_params": run["head_params"],
            "decoder_params": run["decoder_params"],
            "ema_projector_params": run["ema_projector_params"],
            "extra_params_incl_frozen": run["extra_params_incl_frozen"],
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
            "block_probe_fresh_slice_summary":
                run["block_probe_fresh_slice_summary"],
            "decoder_probe_summary": run["decoder_probe_summary"],
            "decoder_probe_fresh_slice_summary":
                run["decoder_probe_fresh_slice_summary"],
            "hidden_rank_summary": run["hidden_rank_summary"],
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

    per_seed = []
    g1_conditions: dict[str, bool] = {}
    g2_conditions: dict[str, bool] = {}
    seeds_summary: dict = {}
    g0_conditions: dict[str, bool] = {
        "config_valid": config_ok,
        "slice_manifest_valid": manifest_ok,
        "manifest_sha_pin_match": manifest_sha ==
        schema.EXPECTED_SLICE_MANIFEST_SHA256,
        "seed_scan_valid": seed_scan_ok,
        "all_12_runs_valid": all_valid,
    }
    if all_valid:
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
                    schema.EXPECTED_SLICE_NAME]["loss"])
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
            and records[rid]["run"]["decoder_params"] ==
            schema.arm_spec(arm_of(rid))["expected_decoder_params"]
            and records[rid]["run"]["ema_projector_params"] ==
            schema.arm_spec(arm_of(rid))[
                "expected_ema_projector_params"]
            and records[rid]["run"]["extra_params_incl_frozen"] ==
            schema.arm_spec(arm_of(rid))[
                "expected_extra_params_incl_frozen"]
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
            if run["checkpoint_sha256"] != ev["checkpoint_model_pt_sha256"]:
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
        fresh_sha_ok = all(
            records[rid]["eval"]["slice_results"][
                schema.EXPECTED_SLICE_NAME]["sha256"] ==
            schema.EXPECTED_SLICE_SHA256
            and records[rid]["eval"]["slice_results"][
                schema.EXPECTED_SLICE_NAME]["verified_sha256"] ==
            schema.EXPECTED_SLICE_SHA256
            and records[rid]["run"]["eval_dev_slice_sha256"] ==
            schema.EXPECTED_SLICE_SHA256
            for rid in run_order)
        reserved_not_used = all(
            records[rid]["eval"]["slices_requested"] ==
            [schema.EXPECTED_SLICE_NAME]
            and set(records[rid]["eval"]["slice_results"]) ==
            {schema.EXPECTED_SLICE_NAME}
            and records[rid]["eval"]["fresh_macro"] is None
            and records[rid]["eval"]["fresh_domains"] == {}
            and records[rid]["eval"]["reserved_r19_slices_scored"] == []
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
        hidden_probe_hashes = {
            records[rid]["eval"]["hidden_probe"]["probe"][
                "window_token_sha256"]
            for rid in run_order}
        e0_windows_identical = len(e0_hashes) == 1
        probe_windows_identical = (
            len(probe_hashes) == 1
            and len(hidden_probe_hashes) == 1
            and probe_hashes.issubset(hidden_probe_hashes))
        no_overlap = False
        if manifest_ok:
            slices = manifest.get("slices", {})
            entry = slices.get(schema.EXPECTED_SLICE_NAME)
            if isinstance(entry, dict):
                t0 = entry["token_start"]
                t1 = entry["token_end_exclusive"]
                reserved = (manifest.get("r19_reference") or {}).get(
                    "reserved_slices") or []
                disjoint = all(
                    (t1 <= e["token_start"] or
                     e["token_end_exclusive"] <= t0)
                    for e in reserved if isinstance(e, dict))
                reserved_by_name = {
                    e.get("name"): e for e in reserved
                    if isinstance(e, dict)}
                explicit = all(
                    name in reserved_by_name
                    and (t1 <= reserved_by_name[name]["token_start"] or
                         reserved_by_name[name]["token_end_exclusive"] <= t0)
                    for name in ("dev_fineweb", "fresh_fineweb_far"))
                r20_ref = (manifest.get("r20_reference") or {}).get(
                    "slice") or {}
                r20_disjoint = (
                    isinstance(r20_ref, dict)
                    and (t1 <= r20_ref.get("token_start", -1) or
                         r20_ref.get("token_end_exclusive", 0) <= t0))
                no_overlap = (
                    t0 >= schema.EXPECTED_SHARD_TOKENS
                    and t1 > t0
                    and t1 <= schema.EXPECTED_FULL_TOKENS
                    and disjoint and explicit and r20_disjoint)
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
            "fresh_slice_sha_match": fresh_sha_ok,
            "no_reserved_slice_scoring": reserved_not_used,
            "manifest_no_overlap_checks": no_overlap,
            "no_forbidden_seeds": bool(
                run_seeds_ok and seed_scan_ok
                and cfg.get("seeds") == list(schema.EXPECTED_SEEDS)),
            "checkpoint_hashes_valid": hashes_ok,
        })

        seed_metrics: dict[int, dict] = {}
        for seed in schema.EXPECTED_SEEDS:
            base_id = schema.run_id_for("base", seed)
            blj_id = schema.run_id_for("blj_only", seed)
            dyn_id = schema.run_id_for("lc_dyn", seed)
            perm_id = schema.run_id_for("lc_perm", seed)
            rec_base = records[base_id]
            rec_blj = records[blj_id]
            rec_dyn = records[dyn_id]
            rec_perm = records[perm_id]
            base_loss = float(rec_base["run"]["eval_loss"])
            blj_loss = float(rec_blj["run"]["eval_loss"])
            dyn_loss = float(rec_dyn["run"]["eval_loss"])
            perm_loss = float(rec_perm["run"]["eval_loss"])
            probe = rec_dyn["eval"]["probes"]
            fresh_probe = rec_dyn["eval"]["block_probe_fresh_slice"]
            dec_probe = rec_dyn["eval"]["decoder_probe"]
            dec_probe_fresh = rec_dyn["eval"]["decoder_probe_fresh_slice"]
            hidden_base = rec_base["eval"]["hidden_probe"]
            hidden_dyn = rec_dyn["eval"]["hidden_probe"]
            hb_probe = hidden_base["probe"]
            hd_probe = hidden_dyn["probe"]
            hb_fresh = hidden_base["fresh_slice"]
            hd_fresh = hidden_dyn["fresh_slice"]
            probe_ratio = (
                float(hd_probe["effective_rank"]) /
                float(hb_probe["effective_rank"])
                if float(hb_probe["effective_rank"]) > 0 else None)
            fresh_ratio = (
                float(hd_fresh["effective_rank"]) /
                float(hb_fresh["effective_rank"])
                if float(hb_fresh["effective_rank"]) > 0 else None)
            lin_probe = dec_probe.get("block_content_linear_probe") or {}
            lin_probe_fresh = (dec_probe_fresh.get(
                "block_content_linear_probe") or {})
            entry = {
                "seed": int(seed),
                "base_fresh_loss": base_loss,
                "blj_only_fresh_loss": blj_loss,
                "lc_dyn_fresh_loss": dyn_loss,
                "lc_perm_fresh_loss": perm_loss,
                "delta_fresh_lc_dyn_minus_base": dyn_loss - base_loss,
                "delta_fresh_lc_dyn_minus_blj_only": dyn_loss - blj_loss,
                "delta_fresh_lc_dyn_minus_perm": dyn_loss - perm_loss,
                "base_e0_loss": float(rec_base["run"]["e0_loss"]),
                "blj_only_e0_loss": float(rec_blj["run"]["e0_loss"]),
                "lc_dyn_e0_loss": float(rec_dyn["run"]["e0_loss"]),
                "lc_perm_e0_loss": float(rec_perm["run"]["e0_loss"]),
                "base_final_train_loss":
                    float(rec_base["run"]["final_train_loss"]),
                "blj_only_final_train_loss":
                    float(rec_blj["run"]["final_train_loss"]),
                "lc_dyn_final_train_loss":
                    float(rec_dyn["run"]["final_train_loss"]),
                "lc_perm_final_train_loss":
                    float(rec_perm["run"]["final_train_loss"]),
                "base_trunk_params":
                    rec_base["run"]["trunk_params"],
                "blj_only_trunk_params":
                    rec_blj["run"]["trunk_params"],
                "blj_only_head_params":
                    rec_blj["run"]["head_params"],
                "blj_only_decoder_params":
                    rec_blj["run"]["decoder_params"],
                "blj_only_ema_projector_params":
                    rec_blj["run"]["ema_projector_params"],
                "blj_only_extra_params_incl_frozen":
                    rec_blj["run"]["extra_params_incl_frozen"],
                "blj_only_total_trainable_params":
                    rec_blj["run"]["total_trainable_params"],
                "lc_dyn_trunk_params":
                    rec_dyn["run"]["trunk_params"],
                "lc_dyn_head_params":
                    rec_dyn["run"]["head_params"],
                "lc_dyn_decoder_params":
                    rec_dyn["run"]["decoder_params"],
                "lc_dyn_ema_projector_params":
                    rec_dyn["run"]["ema_projector_params"],
                "lc_dyn_extra_params_incl_frozen":
                    rec_dyn["run"]["extra_params_incl_frozen"],
                "lc_dyn_total_trainable_params":
                    rec_dyn["run"]["total_trainable_params"],
                "lc_perm_trunk_params":
                    rec_perm["run"]["trunk_params"],
                "lc_perm_head_params":
                    rec_perm["run"]["head_params"],
                "lc_perm_decoder_params":
                    rec_perm["run"]["decoder_params"],
                "lc_perm_ema_projector_params":
                    rec_perm["run"]["ema_projector_params"],
                "lc_perm_extra_params_incl_frozen":
                    rec_perm["run"]["extra_params_incl_frozen"],
                "lc_perm_total_trainable_params":
                    rec_perm["run"]["total_trainable_params"],
                "pred_effective_rank": float(probe["pred_effective_rank"]),
                "pred_energy_fraction": float(probe["pred_energy_fraction"]),
                "pred_mean_cosine": float(probe["pred_mean_cosine"]),
                "target_effective_rank":
                    float(probe["target_effective_rank"]),
                "target_energy_fraction":
                    float(probe["target_energy_fraction"]),
                "target_mean_cosine": float(probe["target_mean_cosine"]),
                "prediction_gain": float(probe["prediction_gain"]),
                "block_loss_probe": float(probe["block_loss"]),
                "copy_loss_probe": float(probe["copy_loss"]),
                "probe_valid_pairs": int(probe["valid_pairs"]),
                "fresh_pred_effective_rank":
                    float(fresh_probe["pred_effective_rank"]),
                "fresh_pred_energy_fraction":
                    float(fresh_probe["pred_energy_fraction"]),
                "fresh_pred_mean_cosine":
                    float(fresh_probe["pred_mean_cosine"]),
                "fresh_target_effective_rank":
                    float(fresh_probe["target_effective_rank"]),
                "fresh_target_energy_fraction":
                    float(fresh_probe["target_energy_fraction"]),
                "fresh_target_mean_cosine":
                    float(fresh_probe["target_mean_cosine"]),
                "fresh_prediction_gain":
                    float(fresh_probe["prediction_gain"]),
                "fresh_block_loss_probe":
                    float(fresh_probe["block_loss"]),
                "fresh_copy_loss_probe":
                    float(fresh_probe["copy_loss"]),
                "fresh_probe_valid_pairs":
                    int(fresh_probe["valid_pairs"]),
                "decoder_ce_truthful":
                    float(dec_probe["decoder_ce_truthful"]),
                "decoder_ce_permuted":
                    float(dec_probe["decoder_ce_permuted"]),
                "decoder_uniform_ce":
                    float(dec_probe["decoder_uniform_ce"]),
                "decoder_ce_gain_vs_uniform":
                    float(dec_probe["decoder_ce_gain_vs_uniform"]),
                "decoder_perm_ce_gap":
                    float(dec_probe["decoder_perm_ce_gap"]),
                "decoder_top1_accuracy":
                    float(dec_probe["decoder_top1_accuracy"]),
                "decoder_top5_accuracy":
                    float(dec_probe["decoder_top5_accuracy"]),
                "decoder_target_token_entropy":
                    float(dec_probe["target_token_entropy"]),
                "decoder_prediction_entropy_mean":
                    float(dec_probe["prediction_entropy_mean"]),
                "decoder_valid_pairs": int(dec_probe["valid_pairs"]),
                "linear_probe_gain_vs_source":
                    lin_probe.get("gain_vs_source"),
                "linear_probe_r2_pred": lin_probe.get("r2_pred"),
                "fresh_decoder_ce_truthful":
                    float(dec_probe_fresh["decoder_ce_truthful"]),
                "fresh_decoder_ce_permuted":
                    float(dec_probe_fresh["decoder_ce_permuted"]),
                "fresh_decoder_ce_gain_vs_uniform":
                    float(dec_probe_fresh["decoder_ce_gain_vs_uniform"]),
                "fresh_decoder_top1_accuracy":
                    float(dec_probe_fresh["decoder_top1_accuracy"]),
                "fresh_decoder_top5_accuracy":
                    float(dec_probe_fresh["decoder_top5_accuracy"]),
                "fresh_decoder_perm_ce_gap":
                    float(dec_probe_fresh["decoder_perm_ce_gap"]),
                "fresh_linear_probe_gain_vs_source":
                    lin_probe_fresh.get("gain_vs_source"),
                "base_hidden_probe_effective_rank":
                    float(hb_probe["effective_rank"]),
                "primary_hidden_probe_effective_rank":
                    float(hd_probe["effective_rank"]),
                "hidden_probe_rank_ratio": probe_ratio,
                "base_hidden_probe_energy_fraction":
                    float(hb_probe["energy_fraction"]),
                "primary_hidden_probe_energy_fraction":
                    float(hd_probe["energy_fraction"]),
                "base_hidden_fresh_effective_rank":
                    float(hb_fresh["effective_rank"]),
                "primary_hidden_fresh_effective_rank":
                    float(hd_fresh["effective_rank"]),
                "hidden_fresh_rank_ratio": fresh_ratio,
                "base_hidden_fresh_energy_fraction":
                    float(hb_fresh["energy_fraction"]),
                "primary_hidden_fresh_energy_fraction":
                    float(hd_fresh["energy_fraction"]),
                "e0_windows_sha256":
                    rec_dyn["eval"]["corpus"]["e0_windows_sha256"],
                "probe_window_token_sha256":
                    probe["window_token_sha256"],
                "fresh_slice_windows_sha256":
                    rec_dyn["eval"]["slice_results"][
                        schema.EXPECTED_SLICE_NAME]["windows_sha256"],
                "hidden_probe_window_token_sha256":
                    hidden_dyn["probe_window_token_sha256"],
                "hidden_fresh_windows_sha256":
                    hidden_dyn["fresh_slice_windows_sha256"],
            }
            seed_metrics[int(seed)] = entry
            per_seed.append(entry)
            seeds_summary[str(seed)] = entry

        g1_conditions = {
            "primary_trunk_params_exact": all(
                seed_metrics[s]["lc_dyn_trunk_params"] ==
                schema.P15_TRUNK_PARAMS
                for s in schema.EXPECTED_SEEDS),
            "primary_head_params_exact": all(
                seed_metrics[s]["lc_dyn_head_params"] ==
                schema.P15_LC_HEAD_PARAMS
                for s in schema.EXPECTED_SEEDS),
            "primary_decoder_params_exact": all(
                seed_metrics[s]["lc_dyn_decoder_params"] ==
                schema.P15_DECODER_PARAMS
                for s in schema.EXPECTED_SEEDS),
            "primary_ema_projector_params_exact": all(
                seed_metrics[s]["lc_dyn_ema_projector_params"] ==
                schema.P15_EMA_PARAMS
                for s in schema.EXPECTED_SEEDS),
            "primary_extra_params_incl_frozen_exact": all(
                seed_metrics[s]["lc_dyn_extra_params_incl_frozen"] ==
                schema.P15_LC_EXTRA_PARAMS_INCL_FROZEN
                for s in schema.EXPECTED_SEEDS),
            "primary_total_trainable_params_exact": all(
                seed_metrics[s]["lc_dyn_total_trainable_params"] ==
                schema.P15_LC_TOTAL_PARAMS
                for s in schema.EXPECTED_SEEDS),
            "pred_effective_rank_ge_5": all(
                pass_block_effective_rank_ge_threshold(
                    seed_metrics[s]["pred_effective_rank"])
                for s in schema.EXPECTED_SEEDS),
            "pred_energy_fraction_ge_0.05": all(
                pass_energy_fraction_ge_threshold(
                    seed_metrics[s]["pred_energy_fraction"])
                for s in schema.EXPECTED_SEEDS),
            "pred_mean_cosine_le_0.95": all(
                pass_mean_cosine_le_threshold(
                    seed_metrics[s]["pred_mean_cosine"])
                for s in schema.EXPECTED_SEEDS),
            "target_effective_rank_ge_5": all(
                pass_block_effective_rank_ge_threshold(
                    seed_metrics[s]["target_effective_rank"])
                for s in schema.EXPECTED_SEEDS),
            "target_energy_fraction_ge_0.05": all(
                pass_energy_fraction_ge_threshold(
                    seed_metrics[s]["target_energy_fraction"])
                for s in schema.EXPECTED_SEEDS),
            "target_mean_cosine_le_0.95": all(
                pass_mean_cosine_le_threshold(
                    seed_metrics[s]["target_mean_cosine"])
                for s in schema.EXPECTED_SEEDS),
            "prediction_gain_ge_0.10": all(
                pass_prediction_gain_ge_threshold(
                    seed_metrics[s]["prediction_gain"])
                for s in schema.EXPECTED_SEEDS),
            "decoder_ce_truthful_le_8.0": all(
                pass_decoder_ce_le_threshold(
                    seed_metrics[s]["decoder_ce_truthful"])
                for s in schema.EXPECTED_SEEDS),
            "decoder_ce_truthful_lt_permuted": all(
                pass_decoder_lt_permuted(
                    seed_metrics[s]["decoder_ce_truthful"],
                    seed_metrics[s]["decoder_ce_permuted"])
                for s in schema.EXPECTED_SEEDS),
            "hidden_rank_preservation_probe": all(
                pass_hidden_rank_ratio_ge_threshold(
                    seed_metrics[s]["primary_hidden_probe_effective_rank"],
                    seed_metrics[s]["base_hidden_probe_effective_rank"])
                for s in schema.EXPECTED_SEEDS),
            "hidden_rank_preservation_fresh": all(
                pass_hidden_rank_ratio_ge_threshold(
                    seed_metrics[s]["primary_hidden_fresh_effective_rank"],
                    seed_metrics[s]["base_hidden_fresh_effective_rank"])
                for s in schema.EXPECTED_SEEDS),
            "hidden_energy_fraction_probe_ge_0.85": all(
                pass_hidden_energy_fraction_ge_threshold(
                    seed_metrics[s][
                        "primary_hidden_probe_energy_fraction"])
                for s in schema.EXPECTED_SEEDS),
            "hidden_energy_fraction_fresh_ge_0.85": all(
                pass_hidden_energy_fraction_ge_threshold(
                    seed_metrics[s][
                        "primary_hidden_fresh_energy_fraction"])
                for s in schema.EXPECTED_SEEDS),
            "ce_finite": all(
                schema.finite_number(
                    records[rid]["run"]["eval_loss"])
                and schema.finite_number(
                    records[rid]["run"]["e0_loss"])
                and schema.finite_number(
                    records[rid]["run"]["final_train_loss"])
                for rid in run_order),
            "base_final_fresh_nll_lt_6.0": all(
                pass_base_fresh_nll_lt_threshold(
                    seed_metrics[s]["base_fresh_loss"])
                for s in schema.EXPECTED_SEEDS),
        }
        deltas = [seed_metrics[s]["delta_fresh_lc_dyn_minus_base"]
                  for s in schema.EXPECTED_SEEDS]
        deltas_perm = [
            seed_metrics[s]["delta_fresh_lc_dyn_minus_perm"]
            for s in schema.EXPECTED_SEEDS]
        deltas_blj = [
            seed_metrics[s]["delta_fresh_lc_dyn_minus_blj_only"]
            for s in schema.EXPECTED_SEEDS]
        mean_delta = _mean(deltas)
        mean_delta_perm = _mean(deltas_perm)
        mean_delta_blj = _mean(deltas_blj)
        mean_base = _mean([seed_metrics[s]["base_fresh_loss"]
                           for s in schema.EXPECTED_SEEDS])
        mean_blj = _mean([seed_metrics[s]["blj_only_fresh_loss"]
                          for s in schema.EXPECTED_SEEDS])
        mean_dyn = _mean([seed_metrics[s]["lc_dyn_fresh_loss"]
                          for s in schema.EXPECTED_SEEDS])
        mean_perm = _mean([seed_metrics[s]["lc_perm_fresh_loss"]
                           for s in schema.EXPECTED_SEEDS])
        n_neg = sum(1 for d in deltas if pass_strict_negative(d))
        n_neg_perm = sum(1 for d in deltas_perm
                         if pass_strict_negative(d))
        n_neg_blj = sum(1 for d in deltas_blj
                        if pass_strict_negative(d))
        g2_conditions = {
            "mean_delta_fresh_le_minus_0.005":
                pass_mean_delta_lte_threshold(mean_delta),
            "per_seed_deltas_fresh_negative_ge_2":
                n_neg >= int(TH["min_negative_seed_deltas"]),
            "mean_lc_dyn_lt_mean_lc_perm": (
                schema.finite_number(mean_dyn)
                and schema.finite_number(mean_perm)
                and float(mean_dyn) < float(mean_perm)),
            "primary_vs_perm_paired_negative_ge_2":
                n_neg_perm >= int(
                    TH["min_paired_deltas_primary_vs_perm_negative"]),
            "mean_lc_dyn_lt_mean_blj_only": (
                schema.finite_number(mean_dyn)
                and schema.finite_number(mean_blj)
                and float(mean_dyn) < float(mean_blj)),
            "primary_vs_blj_only_paired_negative_ge_2":
                n_neg_blj >= int(
                    TH["min_paired_deltas_primary_vs_blj_only_negative"]),
        }
        per_window_diag = []
        for s in schema.EXPECTED_SEEDS:
            base_pw = records[schema.run_id_for("base", s)]["eval"][
                "slice_results"][schema.EXPECTED_SLICE_NAME]["per_window_nll"]
            dyn_pw = records[schema.run_id_for("lc_dyn", s)]["eval"][
                "slice_results"][schema.EXPECTED_SLICE_NAME]["per_window_nll"]
            perm_pw = records[schema.run_id_for("lc_perm", s)]["eval"][
                "slice_results"][schema.EXPECTED_SLICE_NAME]["per_window_nll"]
            blj_pw = records[schema.run_id_for("blj_only", s)]["eval"][
                "slice_results"][schema.EXPECTED_SLICE_NAME]["per_window_nll"]
            per_window_diag.append({
                "seed": int(s),
                "vs_base": _window_delta_stats(dyn_pw, base_pw, rng_seed=0),
                "vs_perm": _window_delta_stats(dyn_pw, perm_pw, rng_seed=1),
                "vs_blj_only": _window_delta_stats(dyn_pw, blj_pw,
                                                   rng_seed=2),
                "note": "non-gating per-window paired NLL diagnostics",
            })
        aggregate_block = {
            "n_runs_valid": len(records),
            "n_runs_expected": schema.EXPECTED_RUNS,
            "n_seeds_valid": len(schema.EXPECTED_SEEDS),
            "mean_base_fresh_loss": mean_base,
            "mean_blj_only_fresh_loss": mean_blj,
            "mean_lc_dyn_fresh_loss": mean_dyn,
            "mean_lc_perm_fresh_loss": mean_perm,
            "mean_delta_fresh": mean_delta,
            "sd_delta_fresh": _sd(deltas),
            "dz_delta_fresh": _dz(mean_delta, _sd(deltas)),
            "ci95_delta_fresh_t": _t_ci95(deltas),
            "n_negative_seed_deltas_fresh": n_neg,
            "mean_delta_fresh_vs_perm": mean_delta_perm,
            "n_negative_paired_deltas_vs_perm": n_neg_perm,
            "mean_delta_fresh_vs_blj_only": mean_delta_blj,
            "n_negative_paired_deltas_vs_blj_only": n_neg_blj,
            "ci95_delta_fresh_vs_blj_only_t": _t_ci95(deltas_blj),
            "ci95_delta_fresh_vs_perm_t": _t_ci95(deltas_perm),
            "mean_base_e0_loss": _mean(
                [seed_metrics[s]["base_e0_loss"]
                 for s in schema.EXPECTED_SEEDS]),
            "mean_blj_only_e0_loss": _mean(
                [seed_metrics[s]["blj_only_e0_loss"]
                 for s in schema.EXPECTED_SEEDS]),
            "mean_lc_dyn_e0_loss": _mean(
                [seed_metrics[s]["lc_dyn_e0_loss"]
                 for s in schema.EXPECTED_SEEDS]),
            "mean_lc_perm_e0_loss": _mean(
                [seed_metrics[s]["lc_perm_e0_loss"]
                 for s in schema.EXPECTED_SEEDS]),
            "primary_probe_health": [
                {k: seed_metrics[s][k] for k in (
                    "seed", "pred_effective_rank",
                    "pred_energy_fraction", "pred_mean_cosine",
                    "target_effective_rank", "target_energy_fraction",
                    "target_mean_cosine", "prediction_gain",
                    "block_loss_probe", "copy_loss_probe",
                    "probe_valid_pairs")}
                for s in schema.EXPECTED_SEEDS],
            "primary_fresh_probe_health": [
                {k: seed_metrics[s][k] for k in (
                    "seed", "fresh_pred_effective_rank",
                    "fresh_pred_energy_fraction", "fresh_pred_mean_cosine",
                    "fresh_target_effective_rank",
                    "fresh_target_energy_fraction",
                    "fresh_target_mean_cosine",
                    "fresh_prediction_gain", "fresh_block_loss_probe",
                    "fresh_copy_loss_probe", "fresh_probe_valid_pairs")}
                for s in schema.EXPECTED_SEEDS],
            "decoder_health": [
                {k: seed_metrics[s][k] for k in (
                    "seed", "decoder_ce_truthful", "decoder_ce_permuted",
                    "decoder_uniform_ce", "decoder_ce_gain_vs_uniform",
                    "decoder_perm_ce_gap", "decoder_top1_accuracy",
                    "decoder_top5_accuracy",
                    "decoder_target_token_entropy",
                    "decoder_prediction_entropy_mean",
                    "decoder_valid_pairs", "linear_probe_gain_vs_source",
                    "linear_probe_r2_pred")}
                for s in schema.EXPECTED_SEEDS],
            "fresh_decoder_health": [
                {k: seed_metrics[s][k] for k in (
                    "seed", "fresh_decoder_ce_truthful",
                    "fresh_decoder_ce_permuted",
                    "fresh_decoder_ce_gain_vs_uniform",
                    "fresh_decoder_top1_accuracy",
                    "fresh_decoder_top5_accuracy",
                    "fresh_decoder_perm_ce_gap",
                    "fresh_linear_probe_gain_vs_source")}
                for s in schema.EXPECTED_SEEDS],
            "hidden_rank_health": [
                {k: seed_metrics[s][k] for k in (
                    "seed", "base_hidden_probe_effective_rank",
                    "primary_hidden_probe_effective_rank",
                    "hidden_probe_rank_ratio",
                    "base_hidden_probe_energy_fraction",
                    "primary_hidden_probe_energy_fraction",
                    "base_hidden_fresh_effective_rank",
                    "primary_hidden_fresh_effective_rank",
                    "hidden_fresh_rank_ratio",
                    "base_hidden_fresh_energy_fraction",
                    "primary_hidden_fresh_energy_fraction")}
                for s in schema.EXPECTED_SEEDS],
            "per_window_diagnostics": per_window_diag,
            "paired_effect_size_note": (
                "Cohen's dz = mean(delta)/sample_sd(delta); None if sd == 0 "
                "or missing; t-CI and per-window bootstrap are non-gating"),
        }
    else:
        aggregate_block = {
            "n_runs_valid": len(records),
            "n_runs_expected": schema.EXPECTED_RUNS,
            "n_seeds_valid": 0,
            "mean_base_fresh_loss": None,
            "mean_blj_only_fresh_loss": None,
            "mean_lc_dyn_fresh_loss": None,
            "mean_lc_perm_fresh_loss": None,
            "mean_delta_fresh": None,
            "sd_delta_fresh": None,
            "dz_delta_fresh": None,
            "ci95_delta_fresh_t": None,
            "n_negative_seed_deltas_fresh": 0,
            "mean_delta_fresh_vs_perm": None,
            "n_negative_paired_deltas_vs_perm": 0,
            "mean_delta_fresh_vs_blj_only": None,
            "n_negative_paired_deltas_vs_blj_only": 0,
            "ci95_delta_fresh_vs_blj_only_t": None,
            "ci95_delta_fresh_vs_perm_t": None,
            "primary_probe_health": [],
            "primary_fresh_probe_health": [],
            "decoder_health": [],
            "fresh_decoder_health": [],
            "hidden_rank_health": [],
            "per_window_diagnostics": [],
        }
        g1_conditions = {
            "primary_trunk_params_exact": False,
            "primary_head_params_exact": False,
            "primary_decoder_params_exact": False,
            "primary_ema_projector_params_exact": False,
            "primary_extra_params_incl_frozen_exact": False,
            "primary_total_trainable_params_exact": False,
            "pred_effective_rank_ge_5": False,
            "pred_energy_fraction_ge_0.05": False,
            "pred_mean_cosine_le_0.95": False,
            "target_effective_rank_ge_5": False,
            "target_energy_fraction_ge_0.05": False,
            "target_mean_cosine_le_0.95": False,
            "prediction_gain_ge_0.10": False,
            "decoder_ce_truthful_le_8.0": False,
            "decoder_ce_truthful_lt_permuted": False,
            "hidden_rank_preservation_probe": False,
            "hidden_rank_preservation_fresh": False,
            "hidden_energy_fraction_probe_ge_0.85": False,
            "hidden_energy_fraction_fresh_ge_0.85": False,
            "ce_finite": False,
            "base_final_fresh_nll_lt_6.0": False,
        }
        g2_conditions = {
            "mean_delta_fresh_le_minus_0.005": False,
            "per_seed_deltas_fresh_negative_ge_2": False,
            "mean_lc_dyn_lt_mean_lc_perm": False,
            "primary_vs_perm_paired_negative_ge_2": False,
            "mean_lc_dyn_lt_mean_blj_only": False,
            "primary_vs_blj_only_paired_negative_ge_2": False,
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
                "all_12_runs_valid", "config_valid",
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
        "per_seed_deltas_fresh": per_seed,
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
                    default="artifacts/jepa_round21_stage0")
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
