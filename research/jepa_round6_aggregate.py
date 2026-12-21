"""Aggregate Round6 run JSONs, verify frozen eval/config, apply prereg gates.

Usage:
  python research/jepa_round6_aggregate.py \
      --artifacts C:/Users/biris/AppData/Local/Temp/opencode/jepa_round6_artifacts \
      --out C:/Users/biris/AppData/Local/Temp/opencode/jepa_round6_artifacts/summary_round6.json
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))

import jepa_round6_adaptive_steps as r6  # noqa: E402

EXPECTED_EVAL_SHA = "1281d111ff8892184c0b72746cc15d8f879313271a3efed2e182fe86cfe27fd4"
MODELS = ("asjepa", "recce", "tokenlm")
SEEDS = (0, 1, 2)
DEPTHS = tuple(str(d) for d in r6.EVAL_DEPTHS)
EXPECTED_CONFIG = {
    "steps": 1500, "batch": 64, "dim": 64, "heads": 4, "ff": 256,
    "slots": 2, "lr": 1e-3, "train_depths": [2, 3, 4, 5, 6],
}


def load_runs(artifacts):
    runs = {}
    problems = []
    for model in MODELS:
        runs[model] = {}
        for seed in SEEDS:
            path = Path(artifacts) / f"run_{model}_s{seed}.json"
            if not path.exists():
                problems.append(f"missing {path}")
                continue
            data = json.loads(path.read_text(encoding="utf-8"))
            if data.get("eval_sha256") != EXPECTED_EVAL_SHA:
                problems.append(f"eval sha mismatch in {path}")
            for key, want in EXPECTED_CONFIG.items():
                if data.get(key) != want:
                    problems.append(f"config {key}={data.get(key)} != {want} in {path}")
            if data.get("seed") != seed or data.get("model") != model:
                problems.append(f"model/seed mismatch in {path}")
            if data.get("eval_seed") != r6.EVAL_SEED:
                problems.append(f"eval seed mismatch in {path}")
            if model == "tokenlm":
                if data.get("lm_layers") != 2 or data.get("lm_ff") != 192:
                    problems.append(f"tokenlm config mismatch in {path}")
            runs[model][seed] = data
    return runs, problems


def frozen_baselines():
    suite = r6.frozen_eval_suite()
    out = {"chance": round(1.0 / r6.STATES, 6), "depths": {}}
    for depth in r6.EVAL_DEPTHS:
        batch = suite[depth]
        starts = (batch["start_ids"][:, 1] - r6.NUM_BASE) % r6.STATES
        final = batch["state_values"][:, depth - 1]
        inst_ids = batch["inst_ids"]
        last_amount = (inst_ids[:, depth - 1, 2] - r6.NUM_BASE) % r6.STATES
        out["depths"][str(depth)] = {
            "identity_accuracy": round(
                float((final == starts).float().mean()), 4),
            "last_operand_accuracy": round(
                float((final == last_amount).float().mean()), 4),
        }
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    runs, problems = load_runs(args.artifacts)
    summary = {
        "prereg": "docs/JEPA_ROUND6_PREREG.md",
        "eval_sha256": EXPECTED_EVAL_SHA,
        "models": {},
        "problems": problems,
        "baselines": frozen_baselines(),
    }
    if problems:
        print(json.dumps(summary, indent=2))
        return 1
    for model in MODELS:
        per_depth = {}
        for depth in DEPTHS:
            vals = [
                runs[model][seed]["depths"][depth]["oracle_accuracy"]
                for seed in SEEDS]
            per_depth[depth] = {
                "mean": round(statistics.mean(vals), 4),
                "seeds": vals,
                "min": min(vals),
                "max": max(vals),
            }
        collapses = [runs[model][seed].get("last_depth_collapse", {})
                     for seed in SEEDS] if model != "tokenlm" else []
        seconds = [runs[model][seed]["seconds"] for seed in SEEDS]
        params = runs[model][0]["params"]
        summary["models"][model] = {
            "params": params,
            "seconds_mean": round(statistics.mean(seconds), 1),
            "depths": per_depth,
            "collapse_mean": {
                key: round(statistics.mean([c[key] for c in collapses]), 4)
                for key in ("effective_rank", "energy_fraction", "mean_cosine")
            } if collapses else None,
        }
    as_m = summary["models"]["asjepa"]["depths"]
    rc = summary["models"]["recce"]["depths"]
    lm = summary["models"]["tokenlm"]["depths"]
    gates = {
        "G1": bool(as_m["6"]["mean"] >= 0.80
                   and as_m["6"]["mean"] >= rc["6"]["mean"] - 0.05),
        "G2": bool(as_m["16"]["mean"] >= 0.50
                   and as_m["32"]["mean"] >= 0.40
                   and as_m["32"]["mean"] - rc["32"]["mean"] >= 0.10),
        "G3": bool(as_m["16"]["mean"] >= lm["16"]["mean"] + 0.20
                   and as_m["32"]["mean"] >= lm["32"]["mean"] + 0.20),
        "G4": bool(summary["models"]["asjepa"]["collapse_mean"]["effective_rank"] >= 8.0
                   and summary["models"]["asjepa"]["collapse_mean"]["energy_fraction"] >= 0.05),
    }
    if all(gates.values()):
        outcome = "PASS"
    elif gates["G2"] and gates["G3"]:
        outcome = "PARTIAL"
    else:
        outcome = "NO-GO"
    summary["gates"] = gates
    summary["outcome"] = outcome
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(summary, indent=2) + "\n",
                              encoding="utf-8")
    print(json.dumps({"gates": gates, "outcome": outcome}, indent=2))
    for model in MODELS:
        row = summary["models"][model]
        print(model, "params=", row["params"], "seconds=", row["seconds_mean"],
              "acc=", {d: row["depths"][d]["mean"] for d in DEPTHS})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
