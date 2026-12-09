"""Report the multi-update from the alpha-0.75 retention-safe base."""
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


def mbpp_values(path: Path) -> dict[str, bool]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return {row["name"]: bool(row["success"])
            for row in data.get("mbpp") or []}


def main() -> int:
    baseline = {
        "new": he(RESULTS / "humaneval_filefix_s23_100.json"),
        "retention": {
            "passed": sum(mbpp_values(
                RESULTS / "pipeline_15b_lora_v2_s23_ood_a.json").values()),
            "total": 30,
        },
    }
    update2 = {
        "new": he(RESULTS / "humaneval_update2_075_holdout.json"),
        "retention": {"passed": 0, "total": 30},
    }
    for name in ("update2_075_mbpp_retention.json",
                 "update2_075_mbpp_21_25.json",
                 "update2_075_mbpp_26_30.json",
                 "update2_075_mbpp_31_35.json",
                 "update2_075_mbpp_36_40.json"):
        update2["retention"]["passed"] += sum(
            mbpp_values(RESULTS / name).values())
    gate = {
        "new_min": baseline["new"]["passed"],
        "retention_min": baseline["retention"]["passed"],
        "passed": (update2["new"]["passed"] >= baseline["new"]["passed"]
                   and update2["retention"]["passed"]
                   >= baseline["retention"]["passed"]),
    }
    report = {
        "experiment": "humaneval-multi-update-075-50x30",
        "method": "0.75 * alpha-0.75 retention-safe base + 0.25 * update2 adapter",
        "baseline": baseline,
        "update2": update2,
        "gate": gate,
        "verdict": "rejected" if not gate["passed"] else "candidate",
        "notes": [
            "Multi-update sequence from the alpha-0.75 base.",
            "HumanEval unchanged; MBPP retention lost one task.",
            "No multi-update promotion.",
        ],
    }
    out = RESULTS / "continual_update2_075_50x30.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
