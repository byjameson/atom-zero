"""Report the L2-SP anchored update from the alpha-0.75 base."""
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
    l2sp = {
        "new": he(RESULTS / "humaneval_l2sp_update2_holdout.json"),
        "retention": {"passed": 0, "total": 30},
    }
    for name in ("l2sp_update2_mbpp_retention.json",
                 "l2sp_update2_mbpp_21_25.json",
                 "l2sp_update2_mbpp_26_30.json",
                 "l2sp_update2_mbpp_31_35.json",
                 "l2sp_update2_mbpp_36_40.json"):
        l2sp["retention"]["passed"] += sum(
            mbpp(RESULTS / name).values())
    gate = {
        "new_min": baseline["new"]["passed"],
        "retention_min": baseline["retention"]["passed"],
        "passed": (l2sp["new"]["passed"] >= baseline["new"]["passed"]
                   and l2sp["retention"]["passed"]
                   >= baseline["retention"]["passed"]),
    }
    report = {
        "experiment": "humaneval-l2sp-update2-50x30",
        "method": "L2-SP anchor to alpha-0.75 base, update-2 data, "
                  "30 steps, rank 32, lr 5e-6, l2sp 0.1",
        "baseline": baseline,
        "l2sp": l2sp,
        "gate": gate,
        "verdict": "rejected" if not gate["passed"] else "candidate",
        "notes": [
            "New skill +1; retention -1.",
            "Strict retention gate rejects the update.",
        ],
    }
    out = RESULTS / "continual_l2sp_update2_50x30.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
