"""Sequential 60-run driver for JEPA Applied Round18 (6 arms x seeds 60-69).

Round18 is the frozen FSV-JEPA protocol
(``docs/JEPA_APPLIED_ROUND18_PREREG.md``).  For each seed, ``ce_dense`` runs
first and saves ``artifacts/model_ce_dense_s<seed>.pt``; target arms
``sol_teacher`` and ``masked_teacher`` then require that same-seed checkpoint
via ``--dense-teacher-checkpoint``.  Remaining control arms run unchanged.
All recipe flags are passed explicitly for provenance.  A run is skipped only
when its artifact pair already exists and passes the same fail-closed check as
the frozen aggregate (plus checkpoint SHA equality); otherwise the driver
fails fast on nonzero exit or invalid output.  ``--seeds`` supports sharding
seeds across pods/attempts (e.g. ``--seeds 60 61 62 63 64``).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROUND = 18
SCHEME = "jepa_applied_round18_fsv_teacher"
SPLIT_VERSION = "skills_v24_applied_round18_eval_v1"
SPLIT_SEED = 20261237
STEPS = 32000
SEEDS = (60, 61, 62, 63, 64, 65, 66, 67, 68, 69)
ORDER = (
    "ce_dense",
    "ce_final",
    "sigreg_only",
    "margin_aux",
    "sol_teacher",
    "masked_teacher",
)
TOTAL_RUNS = len(SEEDS) * len(ORDER)  # 60
TARGET_ARMS = ("sol_teacher", "masked_teacher")
ARM_MODEL = {
    "ce_final": "rolece_final",
    "ce_dense": "rolece_dense",
    "sigreg_only": "rolejepa_final",
    "margin_aux": "rolejepa_final",
    "sol_teacher": "rolejepa_final",
    "masked_teacher": "rolejepa_final",
}
EXPECTED_TRAINABLE_PARAMS = {
    arm: (1791872 if arm in TARGET_ARMS else 1725952) for arm in ORDER}
EXPECTED_FROZEN_TARGET_PARAMS = {
    arm: (1725952 if arm in TARGET_ARMS else 0) for arm in ORDER}
EXPECTED_TOTAL_STATE_PARAMS = {
    arm: EXPECTED_TRAINABLE_PARAMS[arm]
    + EXPECTED_FROZEN_TARGET_PARAMS[arm]
    for arm in ORDER}
EXPECTED_MANIFEST_REL = "research/jepa_applied_round18_eval_manifest.json"
EXPECTED_MANIFEST_SHA = (
    "2260434078d2930cf0fa6365b65f0d9058cdfe3c256a176976c5e92fc4d3089d")
EXPECTED_EVAL_SHA = (
    "bf864b4044b6f071c291eb7db76a2484c5871361489614236a02626654a2464a")
EXPECTED_AUG_MANIFEST_SHA = (
    "f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2")
EXPECTED_CONFIG = {
    "steps": STEPS,
    "batch": 64,
    "dim": 128,
    "heads": 4,
    "layers": 2,
    "ff": 256,
    "hidden": 256,
    "dec_hidden": 256,
    "max_seq": 128,
    "max_answer_tokens": 12,
    "lr": 2e-3,
    "warmup_steps": 100,
    "min_lr_ratio": 0.05,
    "weight_decay": 0.01,
    "grad_clip": 1.0,
    "ema_decay": 0.99,
    "sigreg_weight": 0.1,
    "jepa_weight": 2.0,
    "jepa_target": "solution_teacher",
    "margin_aux_weight": 0.2,
    "margin_aux_target": 1.0,
    "tie_embeddings": True,
    "date_sample_fraction": 0.5,
}


def default_wt() -> Path:
    return Path(os.environ.get("JEPA_ROUND18_WT", "/workspace/jepar18"))


def log_line(wt: Path, msg: str) -> None:
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    with (Path(wt) / "driver.log").open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def build_cmd(arm: str, seed: int, wt: Path | None = None) -> list[str]:
    """Build the frozen per-run command for one Round18 arm/seed."""
    if arm not in ORDER:
        raise ValueError(f"unknown Round18 arm {arm!r}")
    if int(seed) not in SEEDS:
        raise ValueError(f"Round18 seed must be in {SEEDS}, got {seed!r}")
    wt = Path(wt) if wt is not None else default_wt()
    art = wt / "artifacts"
    cmd = [
        sys.executable,
        str(wt / "research" / "jepa_applied_round18_skill_fallback.py"),
        "--arm", arm,
        "--seed", str(seed),
        "--steps", "32000",
        "--batch", "64",
        "--dim", "128",
        "--heads", "4",
        "--layers", "2",
        "--ff", "256",
        "--hidden", "256",
        "--dec-hidden", "256",
        "--max-seq", "128",
        "--max-answer-tokens", "12",
        "--lr", "2e-3",
        "--warmup-steps", "100",
        "--min-lr-ratio", "0.05",
        "--weight-decay", "0.01",
        "--grad-clip", "1.0",
        "--ema-decay", "0.99",
        "--sigreg-weight", "0.1",
        "--jepa-weight", "2.0",
        "--margin-aux-weight", "0.2",
        "--jepa-target", "solution_teacher",
        "--aug-arith", "10000",
        "--aug-date", "10000",
        "--data-dir", str(wt / "data"),
        "--eval-manifest",
        str(wt / "research" / "jepa_applied_round18_eval_manifest.json"),
        "--aug-manifest",
        str(wt / "research" / "jepa_applied_round5_aug_manifest.json"),
        "--device", "cuda",
        "--log-every", "250",
        "--save-model", str(art / f"model_{arm}_s{seed}.pt"),
        "--out", str(art / f"run_{arm}_s{seed}.json"),
    ]
    if arm in TARGET_ARMS:
        cmd += [
            "--dense-teacher-checkpoint",
            str(art / f"model_ce_dense_s{seed}.pt"),
        ]
    return cmd


def _reject_constant(value):
    raise ValueError(f"non-finite JSON constant {value!r}")


_AGG = None


def _aggregate_module(wt: Path):
    global _AGG
    research = str(Path(wt) / "research")
    if research not in sys.path:
        sys.path.insert(0, research)
    if _AGG is None:
        import jepa_applied_round18_aggregate as agg  # noqa: E402
        _AGG = agg
    return _AGG


def run_problems(path: Path, arm: str, seed: int,
                 model_path: Path | None = None,
                 wt: Path | None = None) -> list[str]:
    """Return fail-closed validation problems (empty list = valid pair)."""
    wt = Path(wt) if wt is not None else default_wt()
    path = Path(path)
    if not path.is_file():
        return [f"missing {path}"]
    try:
        raw = path.read_bytes().decode("utf-8")
        data = json.loads(raw, parse_constant=_reject_constant)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        return [f"unreadable {path}: {exc}"]
    if not isinstance(data, dict):
        return [f"run JSON is not an object: {path}"]
    problems: list[str] = []
    try:
        agg = _aggregate_module(wt)
        agg._verify_run(data, arm, seed, path, problems)
    except Exception as exc:  # noqa: BLE001
        return [f"aggregate validation failed for {path}: {exc}"]
    if model_path is not None:
        model_path = Path(model_path)
        if not model_path.is_file():
            problems.append(f"missing model checkpoint {model_path}")
        else:
            want = data.get("saved_model_sha256")
            got = hashlib.sha256(model_path.read_bytes()).hexdigest()
            if got != want:
                problems.append(
                    f"model sha mismatch for {model_path}: {got} != {want}")
    if arm in TARGET_ARMS:
        dense_path = Path(wt) / "artifacts" / f"model_ce_dense_s{seed}.pt"
        if not dense_path.is_file():
            problems.append(f"missing same-seed dense checkpoint {dense_path}")
        else:
            got = hashlib.sha256(dense_path.read_bytes()).hexdigest()
            if got != data.get("dense_teacher_checkpoint_sha256"):
                problems.append(
                    f"dense teacher checkpoint sha mismatch for {arm} seed "
                    f"{seed}: {got} != "
                    f"{data.get('dense_teacher_checkpoint_sha256')}")
    return problems


def parse_seeds(values) -> tuple[int, ...]:
    if not values:
        return SEEDS
    seeds = tuple(int(v) for v in values)
    if len(set(seeds)) != len(seeds):
        raise ValueError("duplicate seeds requested")
    for seed in seeds:
        if seed not in SEEDS:
            raise ValueError(f"Round18 seed must be in {SEEDS}, got {seed}")
    return seeds


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", nargs="+", type=int, default=None,
                        help="subset of frozen seeds 60-69 (sharding)")
    parser.add_argument("--wt", default=str(default_wt()))
    args = parser.parse_args(argv)
    wt = Path(args.wt)
    try:
        seeds = parse_seeds(args.seeds)
    except ValueError as exc:
        parser.error(str(exc))
    art = wt / "artifacts"
    art.mkdir(parents=True, exist_ok=True)
    log_line(wt, f"driver start wt={wt} art={art} seeds={list(seeds)} "
                 f"runs={len(seeds) * len(ORDER)}")
    done_count = 0
    for seed in seeds:
        for arm in ORDER:
            out = art / f"run_{arm}_s{seed}.json"
            model_path = art / f"model_{arm}_s{seed}.pt"
            problems = run_problems(out, arm, seed, model_path=model_path,
                                    wt=wt)
            if not problems:
                done_count += 1
                log_line(wt, f"SKIP existing valid {out.name}")
                continue
            if arm in TARGET_ARMS:
                dense_path = art / f"model_ce_dense_s{seed}.pt"
                if not dense_path.is_file():
                    log_line(wt, f"FAIL {arm} seed={seed} missing dense "
                                 f"checkpoint {dense_path}")
                    return 3
            cmd = build_cmd(arm, seed, wt)
            run_log = art / f"train_{arm}_s{seed}.log"
            log_line(wt, f"START {arm} seed={seed}")
            t0 = time.time()
            with run_log.open("w", encoding="utf-8") as fh:
                proc = subprocess.run(
                    cmd, cwd=str(wt), stdout=fh, stderr=subprocess.STDOUT,
                    text=True, encoding="utf-8", errors="replace")
            elapsed = round(time.time() - t0, 1)
            if proc.returncode != 0:
                log_line(wt, f"FAIL {arm} seed={seed} rc={proc.returncode} "
                             f"elapsed={elapsed}s log={run_log}")
                return proc.returncode
            problems = run_problems(out, arm, seed,
                                    model_path=model_path, wt=wt)
            if problems:
                log_line(wt, f"FAIL {arm} seed={seed} invalid output/"
                             f"{model_path} elapsed={elapsed}s "
                             f"problems={problems[:3]}")
                return 2
            done_count += 1
            log_line(wt, f"DONE {arm} seed={seed} elapsed={elapsed}s")
    log_line(wt, f"ALL {len(seeds) * len(ORDER)} RUNS COMPLETE "
                 f"(validated={done_count})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
