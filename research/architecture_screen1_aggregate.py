"""Local aggregation and pre-registered gate for architecture screen 1.

Reads per-arm ``artifacts/<arm>/run.json`` and ``eval.json`` produced by
``research/architecture_screen1_runner.py``, validates their schemas, computes
the final eval loss delta against the frozen dense63m baseline, and emits a
PASS/FAIL/NO-DATA status per arm plus an overall summary with caveats.

Usage:
  python research/architecture_screen1_aggregate.py \
    --artifacts DIR --out SUMMARY.json [--baseline-loss FLOAT]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_BASELINE_LOSS = 3.3584678508341312
DEFAULT_ARMS = ("muon", "modern", "mtp2")
DEFAULT_TOKENS = 400031744
DEFAULT_STEPS = 3052
DEFAULT_SEED = 20261226
DEFAULT_THRESHOLD = 0.01
DEFAULT_EVAL_WINDOWS = 64
DEFAULT_EVAL_SEQ = 512
CONFIG_FILENAME = "architecture_screen1_config.json"

DEFAULT_CAVEATS = [
    "Single seed screen; a win starts a follow-up confirmation, not a release.",
    "Baseline is a frozen historical dense63m reference whose final val point was reconstructed from final-checkpoint eval.json; baseline is not rerun on this pod.",
    "modern is parameter-matched (ff=2048, 63,027,047 params, -0.57% vs baseline).",
    "mtp2 has +19.85% parameters (75,972,096) due to two untied MTP heads; interpret any win with that capacity caveat.",
    "muon changes the optimizer only and may trade throughput for token efficiency; always report wall time and tok_s.",
]


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def find_metric(obj, names=("loss", "val_loss", "nll")):
    """Extract the first numeric metric named in ``names`` from nested JSON."""
    if isinstance(obj, dict):
        for name in names:
            value = obj.get(name)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                return float(value), name
        for key in ("metrics", "eval", "report", "results"):
            sub = obj.get(key)
            if isinstance(sub, dict):
                found, key_used = find_metric(sub, names)
                if found is not None:
                    return found, key_used
    elif isinstance(obj, list):
        for sub in obj:
            found, key_used = find_metric(sub, names)
            if found is not None:
                return found, key_used
    return None, None


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _finite_number(value) -> bool:
    return _is_number(value) and math.isfinite(float(value))


def load_config(path: Path | None) -> tuple[dict | None, str | None]:
    if path is None:
        return None, None
    try:
        cfg = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return None, f"cannot read config {path}: {exc!r}"
    if not isinstance(cfg, dict) or not isinstance(cfg.get("arms"), dict):
        return None, f"config {path} has no arms mapping"
    return cfg, None


def _expected_from_config(cfg: dict | None) -> dict:
    if not cfg:
        return {
            "name": None,
            "seed": DEFAULT_SEED,
            "tokens": DEFAULT_TOKENS,
            "steps": DEFAULT_STEPS,
            "windows": DEFAULT_EVAL_WINDOWS,
            "seq": DEFAULT_EVAL_SEQ,
            "threshold": DEFAULT_THRESHOLD,
            "baseline_loss": DEFAULT_BASELINE_LOSS,
            "arms": list(DEFAULT_ARMS),
            "arm_params": {},
            "caveats": list(DEFAULT_CAVEATS),
        }
    recipe = cfg.get("recipe", {})
    ev = cfg.get("eval", {})
    decision = cfg.get("decision", {})
    baseline = cfg.get("baseline", {})
    arms = cfg.get("arms", {})
    return {
        "name": cfg.get("name"),
        "seed": int(cfg.get("seed", DEFAULT_SEED)),
        "tokens": int(recipe.get("tokens", DEFAULT_TOKENS)),
        "steps": int(recipe.get("steps", DEFAULT_STEPS)),
        "windows": int(ev.get("windows", DEFAULT_EVAL_WINDOWS)),
        "seq": int(ev.get("seq", DEFAULT_EVAL_SEQ)),
        "threshold": float(decision.get("threshold_nats", DEFAULT_THRESHOLD)),
        "baseline_loss": float(baseline.get("eval_loss", DEFAULT_BASELINE_LOSS)),
        "arms": list(arms.keys()),
        "arm_params": {
            name: arm.get("expected_params")
            for name, arm in arms.items()
            if isinstance(arm, dict)
        },
        "caveats": decision.get("caveats") or list(DEFAULT_CAVEATS),
    }


def _load_json_object(path: Path, label: str, problems: list[str]):
    if not path.is_file():
        problems.append(f"missing {label}")
        return None
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        problems.append(f"corrupt {label}: {exc!r}")
        return None
    if not isinstance(obj, dict) and not (label.endswith("eval.json") and isinstance(obj, list)):
        problems.append(f"invalid {label}: expected JSON object")
        return None
    return obj


def aggregate(
    artifacts_dir: str | Path,
    baseline_loss: float | None = None,
    config_path: str | Path | None = None,
) -> tuple[dict, list[str]]:
    """Aggregate arm artifacts and return ``(summary, problems)``.

    ``problems`` is empty when all expected arms have valid schemas and the
    baseline resolution is consistent. Missing/corrupt arms still fit the
    summary as NO-DATA with the problem recorded.
    """
    artifacts = Path(artifacts_dir)
    if config_path is None:
        candidate = Path(__file__).resolve().parent / CONFIG_FILENAME
        cfg_path = candidate if candidate.is_file() else None
    else:
        cfg_path = Path(config_path)

    problems: list[str] = []
    cfg, cfg_err = load_config(cfg_path)
    if cfg_err:
        problems.append(cfg_err)
    expected = _expected_from_config(cfg)

    cfg_baseline = expected["baseline_loss"]
    if baseline_loss is None:
        resolved_baseline = cfg_baseline
        baseline_source = "config" if cfg else "embedded"
    else:
        resolved_baseline = float(baseline_loss)
        baseline_source = "cli"
    baseline_mismatch = False
    if not _finite_number(resolved_baseline) or resolved_baseline <= 0:
        problems.append(f"invalid baseline loss {resolved_baseline!r}")
        resolved_baseline = cfg_baseline
        baseline_source = "config"
    if baseline_source == "cli":
        if abs(resolved_baseline - cfg_baseline) > 1e-9:
            baseline_mismatch = True
            problems.append(
                f"baseline mismatch: --baseline-loss {resolved_baseline!r} "
                f"differs from config baseline {cfg_baseline!r}"
            )

    if not artifacts.is_dir():
        problems.append(f"artifacts directory not found: {artifacts}")

    threshold = expected["threshold"]
    arms_out: dict[str, dict] = {}
    for arm_name in expected["arms"]:
        arm_problems: list[str] = []
        arm_dir = artifacts / arm_name
        run_label = f"{arm_name}/run.json"
        eval_label = f"{arm_name}/eval.json"
        run = _load_json_object(arm_dir / "run.json", run_label, arm_problems)
        eval_obj = _load_json_object(arm_dir / "eval.json", eval_label, arm_problems)

        run_info: dict = {}
        if isinstance(run, dict):
            required = (
                "schema_version", "arm", "name", "tokens", "steps",
                "train_wall_seconds", "seed", "cmd",
            )
            missing = [k for k in required if k not in run]
            if missing:
                arm_problems.append(
                    f"{arm_name}: run.json missing fields {missing}")
            if run.get("arm") != arm_name:
                arm_problems.append(
                    f"{arm_name}: run.json arm={run.get('arm')!r}")
            if expected["name"] and run.get("name") != expected["name"]:
                arm_problems.append(
                    f"{arm_name}: run.json name={run.get('name')!r} "
                    f"expected {expected['name']!r}")
            if run.get("schema_version") != 1:
                arm_problems.append(
                    f"{arm_name}: unsupported schema_version "
                    f"{run.get('schema_version')!r}")
            if run.get("tokens") != expected["tokens"]:
                arm_problems.append(
                    f"{arm_name}: tokens={run.get('tokens')!r} "
                    f"expected {expected['tokens']}")
            if run.get("steps") != expected["steps"]:
                arm_problems.append(
                    f"{arm_name}: steps={run.get('steps')!r} "
                    f"expected {expected['steps']}")
            if run.get("seed") != expected["seed"]:
                arm_problems.append(
                    f"{arm_name}: seed={run.get('seed')!r} "
                    f"expected {expected['seed']}")
            if not _finite_number(run.get("train_wall_seconds")) \
                    or float(run.get("train_wall_seconds", -1)) < 0:
                arm_problems.append(
                    f"{arm_name}: invalid train_wall_seconds "
                    f"{run.get('train_wall_seconds')!r}")
            if not isinstance(run.get("cmd"), list) or not run.get("cmd"):
                arm_problems.append(f"{arm_name}: run.json cmd must be non-empty list")
            if "baseline_eval_loss" in run and _finite_number(
                    run.get("baseline_eval_loss")):
                if abs(float(run["baseline_eval_loss"]) - cfg_baseline) > 1e-9:
                    problems.append(
                        f"baseline mismatch: {arm_name}/run.json "
                        f"baseline_eval_loss {run['baseline_eval_loss']!r} "
                        f"differs from config baseline {cfg_baseline!r}"
                    )
            wall = run.get("train_wall_seconds")
            tok_s = None
            if _finite_number(wall) and float(wall) > 0 and _finite_number(run.get("tokens")):
                tok_s = float(run["tokens"]) / float(wall)
            run_info = {
                "tokens": run.get("tokens"),
                "steps": run.get("steps"),
                "seed": run.get("seed"),
                "train_wall_seconds": wall,
                "tok_s": tok_s,
                "final_train_val_loss": run.get("final_train_val_loss"),
                "cmd": run.get("cmd"),
                "source": run.get("source"),
                "params_run": run.get("params"),
                "baseline_eval_loss_run": run.get("baseline_eval_loss"),
            }

        eval_entry = None
        eval_loss = None
        eval_key = None
        if isinstance(eval_obj, list):
            if not eval_obj:
                arm_problems.append(f"{arm_name}: eval.json is empty list")
            else:
                eval_entry = eval_obj[0]
        elif isinstance(eval_obj, dict):
            eval_entry = eval_obj
        if eval_entry is not None:
            if not isinstance(eval_entry, dict):
                arm_problems.append(f"{arm_name}: eval entry is not an object")
                eval_entry = None
            else:
                eval_loss, eval_key = find_metric(eval_entry)
                if eval_loss is None:
                    arm_problems.append(
                        f"{arm_name}: eval.json has no scalar loss")
                elif not math.isfinite(eval_loss):
                    arm_problems.append(
                        f"{arm_name}: non-finite eval loss {eval_loss!r}")
                if eval_entry.get("windows") != expected["windows"]:
                    arm_problems.append(
                        f"{arm_name}: eval windows={eval_entry.get('windows')!r} "
                        f"expected {expected['windows']}")
                if eval_entry.get("seq") != expected["seq"]:
                    arm_problems.append(
                        f"{arm_name}: eval seq={eval_entry.get('seq')!r} "
                        f"expected {expected['seq']}")
                if "seen" in eval_entry and eval_entry.get("seen") is not None \
                        and eval_entry.get("seen") != expected["tokens"]:
                    arm_problems.append(
                        f"{arm_name}: eval seen={eval_entry.get('seen')!r} "
                        f"expected {expected['tokens']}")
                if "step" in eval_entry and eval_entry.get("step") is not None \
                        and eval_entry.get("step") != expected["steps"]:
                    arm_problems.append(
                        f"{arm_name}: eval step={eval_entry.get('step')!r} "
                        f"expected {expected['steps']}")

        params = None
        params_expected = expected["arm_params"].get(arm_name)
        if isinstance(eval_entry, dict) and _is_number(eval_entry.get("params")):
            params = int(eval_entry["params"])
            if params_expected is not None and params != int(params_expected):
                arm_problems.append(
                    f"{arm_name}: eval params={params} expected "
                    f"{params_expected}")
        elif isinstance(eval_entry, dict) and params_expected is not None:
            arm_problems.append(f"{arm_name}: eval.json missing params")

        delta = None
        status = "NO-DATA"
        win = False
        if not arm_problems and eval_loss is not None:
            delta = eval_loss - resolved_baseline
            # Compare directly to baseline - threshold so the exact boundary
            # passes without float-subtraction rounding turning it into FAIL.
            win = eval_loss <= resolved_baseline - threshold
            status = "PASS" if win else "FAIL"

        problems.extend(arm_problems)
        arms_out[arm_name] = {
            "status": status,
            "win": win,
            "final_eval_loss": eval_loss,
            "eval_metric_key": eval_key,
            "delta_vs_baseline_nats": delta,
            "threshold_nats": threshold,
            "params": params,
            "params_expected": params_expected,
            "params_match": (
                None if params is None or params_expected is None
                else params == int(params_expected)
            ),
            "eval": eval_entry,
            "problems": arm_problems,
            **run_info,
        }

    # Also report unexpected extra arm directories in artifacts for visibility.
    extra_arms = []
    if artifacts.is_dir():
        known = set(expected["arms"])
        for child in sorted(artifacts.iterdir()):
            if child.is_dir() and child.name not in known and (
                    (child / "run.json").exists()
                    or (child / "eval.json").exists()):
                extra_arms.append(child.name)

    wins = [name for name, rec in arms_out.items() if rec["status"] == "PASS"]
    fails = [name for name, rec in arms_out.items() if rec["status"] == "FAIL"]
    no_data = [name for name, rec in arms_out.items()
               if rec["status"] == "NO-DATA"]
    if wins and not no_data:
        verdict = "ARMS_WIN"
    elif not wins and not no_data:
        verdict = "NO_WIN"
    else:
        verdict = "INCOMPLETE"

    summary = {
        "schema_version": 1,
        "name": expected["name"],
        "generated_utc": now_utc(),
        "artifacts_dir": str(artifacts),
        "config_path": str(cfg_path) if cfg_path else None,
        "config_sha256": (sha256_file(cfg_path)
                          if cfg_path and cfg_path.is_file() else None),
        "baseline": {
            "eval_loss": resolved_baseline,
            "source": baseline_source,
            "config_eval_loss": cfg_baseline,
            "mismatch_with_config": baseline_mismatch,
            "provenance": (cfg or {}).get("baseline", {}).get("source"),
            "reconstruction_caveat": (
                (cfg or {}).get("baseline", {}).get("reconstruction_caveat")
            ),
        },
        "threshold_nats": threshold,
        "integrity_ok": not problems,
        "problems": problems,
        "overall": {
            "verdict": verdict,
            "wins": wins,
            "fails": fails,
            "no_data": no_data,
            "extra_artifact_arms": extra_arms,
        },
        "arms": arms_out,
        "caveats": expected["caveats"],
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
                    help="screen config JSON (defaults to sibling config)")
    args = ap.parse_args()

    summary, problems = aggregate(
        args.artifacts,
        baseline_loss=args.baseline_loss,
        config_path=args.config,
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(out),
        "integrity_ok": summary["integrity_ok"],
        "problems": problems,
        "overall": summary["overall"],
        "arms": {
            name: {
                "status": rec["status"],
                "final_eval_loss": rec["final_eval_loss"],
                "delta_vs_baseline_nats": rec["delta_vs_baseline_nats"],
                "train_wall_seconds": rec["train_wall_seconds"],
                "tok_s": rec["tok_s"],
            }
            for name, rec in summary["arms"].items()
        },
        "baseline": summary["baseline"],
    }, indent=2, sort_keys=True))
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
