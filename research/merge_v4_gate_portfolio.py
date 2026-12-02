"""Merge the full v4 gate outcomes into the 6-model portfolio reports.

The gate already evaluated v4-full on the same 541-570 / 571-600 tasks with the
same prompt. Its first attempt is the greedy sample used by portfolio_eval, so
no GPU run is needed to fill the distill_v4_full slot. The repaired result is
kept separately for the "portfolio + v4 repair" variant.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"
SPLITS = [
    ("clean30", "portfolio_eval_6m_30_60.json"),
    ("second30", "portfolio_eval_6m_60_90.json"),
]
LABELS = ["base", "lora_v1", "lora_v2", "distill_v3",
          "distill_v4_pilot", "distill_v4_full"]


def summarize(tasks: dict, repaired: bool) -> dict:
    by_model = {label: 0 for label in LABELS}
    winners = {}
    portfolio = 0
    for task_id, cell in tasks.items():
        passed = []
        for label in LABELS:
            entry = cell.get(label, {})
            ok = bool(entry.get("passed"))
            if label == "distill_v4_full" and repaired:
                ok = bool(entry.get("passed_any", ok))
            if ok:
                by_model[label] += 1
                passed.append(label)
        if passed:
            portfolio += 1
            winners[str(task_id)] = passed
    return {"tasks": len(tasks), "by_model": by_model,
            "portfolio": portfolio, "winners": winners}


def main() -> None:
    gate = json.loads((RESULTS / "gate_v4_374.json").read_text(encoding="utf-8"))
    out = {}
    for split, name in SPLITS:
        report = json.loads((RESULTS / name).read_text(encoding="utf-8"))
        tasks = report["mbpp_clean30"]["tasks"]
        records = {int(row["task_id"]): row["outcomes"]
                   for row in gate[split]["records"]}
        for task_id, cell in tasks.items():
            outcomes = records.get(int(task_id), [])
            cell["distill_v4_full"] = {
                "passed": bool(outcomes and outcomes[0]),
                "passed_any": bool(any(outcomes)),
                "outcomes": outcomes,
                "source": "gate_v4_374",
            }
        fresh = report["agent_fresh"]["tasks"]
        fresh_rows = {row["name"]: row for row in gate["agent"]["fresh"]["rows"]}
        for name_, cell in fresh.items():
            row = fresh_rows.get(name_, {})
            cell["distill_v4_full"] = {
                "passed": bool(row.get("pass_at_1")),
                "passed_any": bool(row.get("pass_at_k")),
                "source": "gate_v4_374",
            }
        out[split] = {
            "greedy": summarize(tasks, repaired=False),
            "with_v4_repair": summarize(tasks, repaired=True),
            "fresh_greedy": summarize(fresh, repaired=False),
            "fresh_with_v4_repair": summarize(fresh, repaired=True),
        }
        report["mbpp_clean30"]["summary"] = out[split]["greedy"]
        report["agent_fresh"]["summary"] = out[split]["fresh_greedy"]
        (RESULTS / name).write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (RESULTS / "portfolio_eval_6m_merged.json").write_text(
        json.dumps(out, indent=2) + "\n", encoding="utf-8")
    for split, data in out.items():
        print(split, "greedy", data["greedy"]["portfolio"],
              "repair", data["with_v4_repair"]["portfolio"],
              "fresh", data["fresh_greedy"]["portfolio"],
              "fresh_repair", data["fresh_with_v4_repair"]["portfolio"])
        print("  by_model", data["greedy"]["by_model"])
        print("  unique greedy + v4-full:", sorted(
            tid for tid, winners in data["greedy"]["winners"].items()
            if winners == ["distill_v4_full"]))


if __name__ == "__main__":
    main()
