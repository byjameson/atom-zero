"""Aggregate Round10 run JSONs, verify frozen eval/config, apply prereg gates."""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))

import jepa_round10_sparse_supervision as r8  # noqa: E402

EXPECTED_EVAL_SHA = "3306516007357d82436da43ea667a3043ab10fc7ceed4ef0da8ec1d221887059"
MODELS = ("rolejepa_final", "rolece_final", "rolece_dense", "tokenlm")
SEEDS = (0, 1, 2)
DEPTHS = tuple(str(d) for d in r8.EVAL_DEPTHS)
EXPECTED_CONFIG = {
    "steps": 500, "batch": 64, "dim": 64, "hidden": 192,
    "heads": 4, "lm_ff": 192, "lm_layers": 2, "lr": 1e-3,
    "train_depth": 4, "schedule": "fixed_depth",
}


def load_runs(artifacts):
    runs, problems = {}, []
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
            if data.get("eval_seed") != r8.EVAL_SEED:
                problems.append(f"eval seed mismatch in {path}")
            runs[model][seed] = data
    return runs, problems


def frozen_baselines():
    suite = r8.frozen_eval_suite()
    out = {"chance": round(1.0 / r8.STATES, 6), "depths": {}}
    for depth in r8.EVAL_DEPTHS:
        batch = suite[depth]
        starts = (batch["start_ids"][:, 1] - r8.NUM_BASE) % r8.STATES
        final = batch["state_values"][:, depth - 1]
        inst_ids = batch["inst_ids"]
        last_amount = (inst_ids[:, depth - 1, 2] - r8.NUM_BASE) % r8.STATES
        out["depths"][str(depth)] = {
            "identity_accuracy": round(float((final == starts).float().mean()), 4),
            "last_operand_accuracy": round(float((final == last_amount).float().mean()), 4),
        }
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    runs, problems = load_runs(args.artifacts)
    summary = {
        "prereg": "docs/JEPA_ROUND10_PREREG.md",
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
            vals = [runs[model][seed]["depths"][depth]["oracle_accuracy"]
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
        summary["models"][model] = {
            "params": [runs[model][seed].get("params") for seed in SEEDS],
            "trainable": [runs[model][seed].get("trainable") for seed in SEEDS],
            "seconds_mean": round(statistics.mean(seconds), 1),
            "depths": per_depth,
            "collapse_mean": {
                key: round(statistics.mean([c[key] for c in collapses]), 4)
                for key in ("effective_rank", "energy_fraction", "mean_cosine")
            } if collapses else None,
        }
    as_m = summary["models"]["rolejepa_final"]["depths"]
    rc_final = summary["models"]["rolece_final"]["depths"]
    rc_dense = summary["models"]["rolece_dense"]["depths"]
    lm = summary["models"]["tokenlm"]["depths"]
    gates = {
        "G1": bool(as_m["4"]["mean"] >= 0.85
                   and rc_dense["4"]["mean"] >= 0.85),
        "G2": bool(as_m["16"]["mean"] >= 0.80
                   and as_m["32"]["mean"] >= 0.60
                   and rc_dense["16"]["mean"] >= 0.80),
        "G3": bool(as_m["4"]["mean"] - rc_final["4"]["mean"] >= 0.10
                   and as_m["16"]["mean"] - rc_final["16"]["mean"] >= 0.10
                   and as_m["32"]["mean"] - rc_final["32"]["mean"] >= 0.10),
        "G4": bool(as_m["16"]["mean"] >= lm["16"]["mean"] + 0.20
                   and as_m["32"]["mean"] >= lm["32"]["mean"] + 0.20),
    }
    if all(gates.values()):
        outcome = "PASS"
    elif gates["G1"] and gates["G2"]:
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
        print(model, "params=", row["params"][0], "trainable=", row["trainable"][0],
              "seconds=", row["seconds_mean"],
              "acc=", {d: row["depths"][d]["mean"] for d in DEPTHS})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
