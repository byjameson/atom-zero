"""Sequential 20-run driver for JEPA Applied Round16 (seeds 40-44).

Round16 is the frozen Candidate #2 soft outcome-distribution JEPA protocol.
The driver runs, for each seed in order, ``rolece_dense`` (which trains the
dense-CE teacher and saves ``teacher_outcome_topk_s<seed>.pt``), then
``rolejepa_final`` (which consumes that exact same-seed target file through
``--teacher-outcome-topk``), then ``rolece_final`` and ``tokenlm``.  All 20
runs pass ``--eval-manifest`` and ``--out``; no Round15 latent/rollout flags
are used.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROUND = 16
SCHEME = "jepa_applied_round16_soft_outcome"
SPLIT_VERSION = "skills_v24_applied_candidate2_eval_v1"
SPLIT_SEED = 20261235
SEEDS = (40, 41, 42, 43, 44)
ORDER = ("rolece_dense", "rolejepa_final", "rolece_final", "tokenlm")
EXPECTED_PARAMS = {
    "rolece_dense": 1725952,
    "rolejepa_final": 1791872,
    "rolece_final": 1725952,
    "tokenlm": 1330304,
}
EXPECTED_AUG_MANIFEST_SHA = (
    "f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2")
TARGET_FORMAT = "jepa_candidate2_soft_outcome_topk_v1"


def default_wt() -> Path:
    return Path(os.environ.get("JEPA_ROUND16_WT", "/workspace/jepar16"))


def build_cmd(model: str, seed: int, wt: Path | None = None) -> list[str]:
    """Build the frozen per-run command (all 20 runs include eval/out)."""
    if model not in ORDER:
        raise ValueError(f"unknown Round16 model {model!r}")
    if int(seed) not in SEEDS:
        raise ValueError(f"Round16 seed must be in {SEEDS}, got {seed!r}")
    wt = Path(wt) if wt is not None else default_wt()
    art = wt / "artifacts"
    # When the driver is copied to the pod bundle root, the trainer lives in
    # research/; on the repository the same relative path is valid.
    cmd = [
        sys.executable,
        str(wt / "research" / "jepa_applied_round16_skill_fallback.py"),
    ] + [
        "--model", model, "--seed", str(seed),
        "--steps", "32000",
        "--aug-arith", "10000", "--aug-date", "10000",
        "--batch", "64", "--dim", "128", "--heads", "4", "--layers", "2",
        "--ff", "256", "--hidden", "256", "--dec-hidden", "256",
        "--max-seq", "128", "--max-answer-tokens", "12",
        "--lr", "2e-3", "--warmup-steps", "100",
        "--min-lr-ratio", "0.05", "--weight-decay", "0.01",
        "--grad-clip", "1.0", "--ema-decay", "0.99",
        "--sigreg-weight", "0.1", "--jepa-weight", "2.0",
        "--jepa-target", "soft_outcome",
        "--outcome-topk", "16", "--outcome-temperature", "1.0",
        "--data-dir", str(wt / "data"),
        "--eval-manifest", str(wt / "research" /
                                 "jepa_applied_round16_eval_manifest.json"),
        "--aug-manifest", str(wt / "research" /
                               "jepa_applied_round5_aug_manifest.json"),
        "--device", "cuda", "--log-every", "250",
        "--save-model", str(art / f"model_{model}_aug_s{seed}.pt"),
        "--out", str(art / f"run_{model}_s{seed}.json"),
    ]
    if model == "rolece_dense":
        cmd += ["--save-outcome-topk",
                str(art / f"teacher_outcome_topk_s{seed}.pt")]
    if model == "rolejepa_final":
        cmd += ["--teacher-outcome-topk",
                str(art / f"teacher_outcome_topk_s{seed}.pt")]
    return cmd


def _expected_meta(seed: int) -> dict:
    return {
        "format": TARGET_FORMAT,
        "round": ROUND,
        "scheme": SCHEME,
        "model": "rolece_dense",
        "split_version": "skills_v24_train_stratified_applied_v1",
        "split_seed": 17,
        "teacher_seed": int(seed),
        "outcome_loss": "topk_soft_ce",
        "topk": 16,
        "temperature": 1.0,
        "vocab_size": 8193,
        "example_count": 23360,
        "step_outcome_count": 35040,
        "result_position_count": 158044,
        "example_ids_sha256": (
            "063aafc524c5eecc37eeb366edaacf49b86c63f486eab8e2b588971d83b45fd1"),
    }


def valid_run(path: Path, model: str, seed: int) -> bool:
    """Fail-closed validity check for one Round16 run JSON."""
    path = Path(path)
    if not path.exists():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return False
    ok = (
        data.get("round") == ROUND
        and data.get("scheme") == SCHEME
        and data.get("model") == model
        and data.get("seed") == seed
        and data.get("diagnostic") is False
        and data.get("frozen_eval") is True
        and data.get("split_version") == SPLIT_VERSION
        and data.get("split_seed") == SPLIT_SEED
        and data.get("jepa_target") == "soft_outcome"
        and data.get("jepa_weight") == 2.0
        and data.get("sigreg_weight") == 0.1
        and data.get("outcome_topk") == 16
        and data.get("outcome_temperature") == 1.0
        and data.get("outcome_loss") == "topk_soft_ce"
        and data.get("jepa_predictor_residual", False) is False
        and data.get("steps_configured") == 32000
        and data.get("steps_completed") == 32000
        and data.get("params") == EXPECTED_PARAMS[model]
        and bool(data.get("saved_model_sha256"))
    )
    if not ok:
        return False
    if model == "rolece_dense":
        meta = data.get("outcome_topk_meta") or {}
        ok = (
            bool(data.get("saved_outcome_topk_sha256"))
            and not data.get("teacher_outcome_topk_sha256")
            and data.get("saved_model_sha256") == meta.get(
                "teacher_checkpoint_sha256")
            and {k: v for k, v in meta.items()
                 if k != "teacher_checkpoint_sha256"} == _expected_meta(seed)
        )
    elif model == "rolejepa_final":
        meta = data.get("outcome_topk_meta") or {}
        ok = (
            bool(data.get("teacher_outcome_topk_sha256"))
            and not data.get("saved_outcome_topk_sha256")
            and bool(meta.get("teacher_checkpoint_sha256"))
            and {k: v for k, v in meta.items()
                 if k != "teacher_checkpoint_sha256"} == _expected_meta(seed)
        )
    else:
        ok = (
            not data.get("saved_outcome_topk_sha256")
            and not data.get("teacher_outcome_topk_sha256")
            and data.get("outcome_topk_meta") is None
        )
    return bool(ok)


def log_line(wt: Path, msg: str) -> None:
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    with (Path(wt) / "driver.log").open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def main(argv=None) -> int:
    wt = default_wt()
    art = wt / "artifacts"
    art.mkdir(parents=True, exist_ok=True)
    log_line(wt, f"driver start wt={wt} art={art}")
    for seed in SEEDS:
        for model in ORDER:
            out = art / f"run_{model}_s{seed}.json"
            model_path = art / f"model_{model}_aug_s{seed}.pt"
            if valid_run(out, model, seed) and model_path.is_file():
                log_line(wt, f"SKIP existing valid {out.name}")
                continue
            cmd = build_cmd(model, seed, wt)
            run_log = art / f"train_{model}_s{seed}.log"
            log_line(wt, f"START {model} seed={seed}")
            t0 = time.time()
            with run_log.open("w", encoding="utf-8") as fh:
                proc = subprocess.run(
                    cmd, cwd=str(wt), stdout=fh, stderr=subprocess.STDOUT,
                    text=True, encoding="utf-8", errors="replace")
            elapsed = round(time.time() - t0, 1)
            if proc.returncode != 0:
                log_line(wt, f"FAIL {model} seed={seed} rc={proc.returncode} "
                             f"elapsed={elapsed}s log={run_log}")
                return proc.returncode
            if not valid_run(out, model, seed) or not model_path.is_file():
                log_line(wt, f"FAIL {model} seed={seed} invalid output/"
                             f"{model_path} elapsed={elapsed}s")
                return 2
            log_line(wt, f"DONE {model} seed={seed} elapsed={elapsed}s")
    log_line(wt, "ALL 20 RUNS COMPLETE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
