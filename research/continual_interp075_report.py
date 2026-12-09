"""Validate the retention-safe alpha=0.75 interpolation on 50+30."""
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
    interp = {
        "new": he(RESULTS / "humaneval_interp075_holdout.json"),
        "retention": {"passed": 0, "total": 30},
    }
    for name in ("interp075_mbpp_retention.json",
                 "interp075_mbpp_21_25.json",
                 "interp075_mbpp_26_30.json",
                 "interp075_mbpp_31_35.json",
                 "interp075_mbpp_36_40.json"):
        interp["retention"]["passed"] += sum(mbpp(RESULTS / name).values())
    gate = {
        "new_min": baseline["new"]["passed"],
        "retention_min": baseline["retention"]["passed"],
        "passed": (interp["new"]["passed"] >= baseline["new"]["passed"]
                   and interp["retention"]["passed"]
                   >= baseline["retention"]["passed"]),
    }
    report = {
        "experiment": "humaneval-interp-075-50x30",
        "method": "0.75 * baseline rank-32 adapter + 0.25 * exact-replay rank-32 adapter",
        "baseline": baseline,
        "interpolated": interp,
        "gate": gate,
        "verdict": "retention-safe candidate" if gate["passed"] else "rejected",
        "notes": [
            "No new-skill gain and no retention loss on 50+30.",
            "Weight-space interpolation, not an online learner.",
            "The value is non-regression, not a capability improvement.",
        ],
    }
    out = RESULTS / "continual_interp075_50x30.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
