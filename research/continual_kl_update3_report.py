"""Report the second KL-constrained update from the first KL candidate."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"


def he(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = [row for row in data["results"]
            if row["task_id"] in {f"HumanEval/{i}" for i in range(50, 100)}]
    return {"passed": sum(bool(row["success"]) for row in rows),
            "total": len(rows)}


def mbpp(path: Path) -> dict[str, bool]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return {row["name"]: bool(row["success"])
            for row in data.get("mbpp") or []}


def main() -> int:
    baseline = {
        "new": he(RESULTS / "humaneval_filefix_s23_100.json"),
        "retention": {
            "passed": sum(mbpp(RESULTS / "pipeline_15b_lora_v2_s23_ood_a.json").values()),
            "total": 30,
        },
    }
    update3 = {
        "new": he(RESULTS / "humaneval_kl_update3_holdout.json"),
        "retention": {"passed": 0, "total": 30},
    }
    for name in ("kl_update3_mbpp_retention.json",
                 "kl_update3_mbpp_21_25.json",
                 "kl_update3_mbpp_26_30.json",
                 "kl_update3_mbpp_31_35.json",
                 "kl_update3_mbpp_36_40.json"):
        update3["retention"]["passed"] += sum(
            mbpp(RESULTS / name).values())
    gate = {
        "new_min": baseline["new"]["passed"],
        "retention_min": baseline["retention"]["passed"],
        "passed": (update3["new"]["passed"] >= baseline["new"]["passed"]
                   and update3["retention"]["passed"]
                   >= baseline["retention"]["passed"]),
    }
    report = {
        "experiment": "humaneval-kl-update3-50x30",
        "method": "KL to first KL candidate, update-3 data (HumanEval 40-49 "
                  "+ MBPP 11-40 replay), 15 steps, rank 32, lr 5e-6, "
                  "beta 1.0, temp 2.0",
        "baseline": baseline,
        "update3": update3,
        "gate": gate,
        "verdict": "rejected" if not gate["passed"] else "candidate",
        "notes": [
            "Second KL update from the first KL candidate.",
            "New skill +2; retention -1.",
            "No multi-update promotion.",
        ],
    }
    out = RESULTS / "continual_kl_update3_50x30.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
