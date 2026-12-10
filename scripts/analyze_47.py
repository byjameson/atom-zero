"""Analyze the paired 4.7 repair-mix result."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from huggingface_hub import HfApi, hf_hub_download

ROOT = Path(__file__).resolve().parents[1]
REPO = "byjameson/atom-zero-47-results"
SEEDS = ("13", "17", "23")
ARMS = ("r100", "r48")
TOKEN = (ROOT / "tmp" / "hf_token.txt").read_text(
    encoding="utf-8", errors="replace").strip()
DEST = ROOT / "research" / "results" / "atomzero_47"

api = HfApi(token=TOKEN)


def load(arm: str, seed: str) -> dict:
    name = f"summary_{arm}_s{seed}.json"
    path = hf_hub_download(REPO, name, repo_type="model",
                           local_dir=str(DEST), token=TOKEN,
                           force_download=True)
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main() -> int:
    data = {(arm, seed): load(arm, seed) for arm in ARMS for seed in SEEDS}
    rows = []
    for seed in SEEDS:
        r100 = data[("r100", seed)]
        r48 = data[("r48", seed)]
        delta = int(r48["ood_a_clean_passed"]) - int(
            r100["ood_a_clean_passed"])
        rows.append({
            "seed": seed,
            "r100_ood_a_clean": f"{r100['ood_a_clean_passed']}/"
                                f"{r100['ood_a_clean_examples']}",
            "r48_ood_a_clean": f"{r48['ood_a_clean_passed']}/"
                               f"{r48['ood_a_clean_examples']}",
            "delta_clean_ood_a": delta,
            "r100_ood_a_raw": f"{r100['ood_a_raw_passed']}/"
                              f"{r100['ood_a_raw_examples']}",
            "r48_ood_a_raw": f"{r48['ood_a_raw_passed']}/"
                             f"{r48['ood_a_raw_examples']}",
            "r100_ood_b_clean": f"{r100['ood_b_clean_passed']}/"
                                f"{r100['ood_b_clean_examples']}",
            "r48_ood_b_clean": f"{r48['ood_b_clean_passed']}/"
                               f"{r48['ood_b_clean_examples']}",
            "r100_authored": f"{r100['authored_passed']}/"
                             f"{r100['authored_examples']}",
            "r48_authored": f"{r48['authored_passed']}/"
                            f"{r48['authored_examples']}",
            "r100_tool_gate": bool(r100["tool_gate"]["pass"]),
            "r48_tool_gate": bool(r48["tool_gate"]["pass"]),
        })

    deltas = [row["delta_clean_ood_a"] for row in rows]
    total_delta = sum(deltas)
    positive = sum(1 for value in deltas if value > 0)
    total_b100 = sum(int(data[("r100", seed)]["ood_b_clean_passed"])
                     for seed in SEEDS)
    total_b48 = sum(int(data[("r48", seed)]["ood_b_clean_passed"])
                    for seed in SEEDS)
    total_a100 = sum(int(data[("r100", seed)]["authored_passed"])
                     for seed in SEEDS)
    total_a48 = sum(int(data[("r48", seed)]["authored_passed"])
                    for seed in SEEDS)
    causal = {
        "sum_delta_ge_3": total_delta >= 3,
        "positive_seeds_ge_2": positive >= 2,
        "ood_b_noninferior": total_b48 >= total_b100 - 2,
        "authored_noninferior": total_a48 >= total_a100 - 1,
    }
    causal_pass = all(causal.values())
    if total_delta <= 2:
        verdict = "consistent with seed variance; no data change"
    elif causal_pass:
        verdict = "repair-mix supported; schedule a fresh candidate"
    else:
        verdict = "trade-off or inconclusive; do not schedule a release"

    absolute = []
    for seed in SEEDS:
        row = data[("r48", seed)]
        checks = {
            "raw_ood_a": int(row["ood_a_raw_passed"]) >= 9,
            "clean_ood_b": int(row["ood_b_clean_passed"]) >= 10,
            "authored": int(row["authored_passed"]) >= 12,
            "tool_gate": bool(row["tool_gate"]["pass"]),
        }
        absolute.append({"seed": seed, "checks": checks,
                         "pass": all(checks.values())})

    payload = {
        "arms": {arm: {seed: data[(arm, seed)] for seed in SEEDS}
                 for arm in ARMS},
        "per_seed": rows,
        "paired": {
            "sum_delta_clean_ood_a": total_delta,
            "positive_seeds": positive,
            "ood_b_r100_total": total_b100,
            "ood_b_r48_total": total_b48,
            "authored_r100_total": total_a100,
            "authored_r48_total": total_a48,
            "causal_checks": causal,
            "causal_support": causal_pass,
        },
        "absolute_r48": absolute,
        "absolute_r48_pass_count": sum(1 for item in absolute
                                       if item["pass"]),
        "verdict": verdict,
        "caveat": "Paired diagnostic only; no adapter is published from 4.7.",
    }
    DEST.mkdir(parents=True, exist_ok=True)
    out = DEST / "analysis.json"
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"per_seed": rows, "paired": payload["paired"],
                      "absolute_r48": absolute,
                      "verdict": verdict}, indent=2))
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
