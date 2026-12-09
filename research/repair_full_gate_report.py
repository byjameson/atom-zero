"""Full gate for the repair-focused adapter.

Checks the same slices as update6: HumanEval 50-99, MBPP 11-40 and clean
MBPP 41-99. Promotion requires no regression on any slice.
"""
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


def total(paths: list[Path]) -> dict:
    values: dict[str, bool] = {}
    for path in paths:
        values.update(mbpp(path))
    return {"passed": sum(values.values()), "total": len(values)}


def main() -> int:
    parent_report = json.loads(
        (RESULTS / "continual_kl_update3_b2_50x30.json").read_text(
            encoding="utf-8"))
    parent = {
        "new": parent_report["update"]["new"],
        "retention": parent_report["update"]["retention"],
        "clean_41_99": total([
            RESULTS / "mbpp_clean_kl2_41_50.json",
            RESULTS / "mbpp_clean_kl2_51_60.json",
            RESULTS / "mbpp_clean_kl2_61_70.json",
            RESULTS / "mbpp_clean_kl2_71_80.json",
            RESULTS / "mbpp_clean_kl2_81_90.json",
            RESULTS / "mbpp_clean_kl2_91_99.json",
        ]),
    }
    update = {
        "new": he(RESULTS / "humaneval_repair_objective_holdout.json"),
        "retention": total([
            RESULTS / "repair_objective_mbpp_11_20.json",
            RESULTS / "repair_objective_mbpp_21_25.json",
            RESULTS / "repair_objective_mbpp_26_30.json",
            RESULTS / "repair_objective_mbpp_31_35.json",
            RESULTS / "repair_objective_mbpp_36_40.json",
        ]),
        "clean_41_99": total([
            RESULTS / "mbpp_clean_repair_41_50.json",
            RESULTS / "mbpp_clean_repair_51_60.json",
            RESULTS / "mbpp_clean_repair_61_70.json",
            RESULTS / "mbpp_clean_repair_71_80.json",
            RESULTS / "mbpp_clean_repair_81_90.json",
            RESULTS / "mbpp_clean_repair_91_99.json",
        ]),
    }
    complete = {
        "human_eval_50": update["new"]["total"] == 50,
        "standard_mbpp_30": update["retention"]["total"] == 30,
        "clean_41_99": update["clean_41_99"]["total"] == 59,
        "parent_clean_59": parent["clean_41_99"]["total"] == 59,
    }
    gate = {
        "new_min": parent["new"]["passed"],
        "retention_min": parent["retention"]["passed"],
        "clean_min": parent["clean_41_99"]["passed"],
        "complete": complete,
        "passed": (all(complete.values())
                   and update["new"]["passed"] >= parent["new"]["passed"]
                   and update["retention"]["passed"]
                   >= parent["retention"]["passed"]
                   and update["clean_41_99"]["passed"]
                   >= parent["clean_41_99"]["passed"]),
    }
    report = {
        "experiment": "repair-objective-full-gate",
        "method": "repair-focused SFT from beta-2.0, 1411 filtered rows, "
                  "60 steps, KL beta 2.0, rank 32, lr 3e-6",
        "data_disjointness": {
            "humaneval_holdout": "50-99",
            "standard_mbpp_retention": "11-40",
            "clean_mbpp_retention": "41-99",
            "repair_training_tasks": "MBPP 101-974; no task IDs 11-99",
            "overlap": "none on MBPP 11-99",
        },
        "parent": parent,
        "update": update,
        "gate": gate,
        "verdict": "candidate" if gate["passed"] else "rejected",
    }
    out = RESULTS / "repair_objective_full_gate.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
