"""Report the second-seed replication with the larger clean MBPP slice.

Gates:
- HumanEval 50-99 strictly above the update6 parent (28/50);
- standard MBPP 11-40 at least 12/30;
- clean MBPP 41-70 at least 16/30;
- larger clean MBPP 41-99 at least the parent's 41-99 score.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"
AUDITED_LEAKS = ("mbpp_49", "mbpp_67")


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


def total(paths: list[Path], exclude: tuple[str, ...] = ()) -> dict:
    values: dict[str, bool] = {}
    for path in paths:
        values.update(mbpp(path))
    if exclude:
        values = {name: success for name, success in values.items()
                  if name not in exclude}
    return {"passed": sum(values.values()), "total": len(values)}


def main() -> int:
    parent_report = json.loads(
        (RESULTS / "continual_kl_update6_50x30_clean.json").read_text(
            encoding="utf-8"))
    parent_41_99 = [
        RESULTS / "mbpp_clean_u6_41_50.json",
        RESULTS / "mbpp_clean_u6_51_60.json",
        RESULTS / "mbpp_clean_u6_61_70.json",
        RESULTS / "mbpp_clean_u6_71_80.json",
        RESULTS / "mbpp_clean_u6_81_90.json",
        RESULTS / "mbpp_clean_u6_91_99.json",
    ]
    parent = {
        "new": parent_report["update"]["new"],
        "retention": parent_report["update"]["retention"],
        "clean_41_70": parent_report["clean_retention"]["update"],
        "clean_41_70_raw": parent_report["clean_retention"]["raw"]["update"],
        "clean_41_99": total(parent_41_99, AUDITED_LEAKS),
        "clean_41_99_raw": total(parent_41_99),
    }
    beta2_41_99 = [
        RESULTS / "mbpp_clean_kl2_41_50.json",
        RESULTS / "mbpp_clean_kl2_51_60.json",
        RESULTS / "mbpp_clean_kl2_61_70.json",
        RESULTS / "mbpp_clean_kl2_71_80.json",
        RESULTS / "mbpp_clean_kl2_81_90.json",
        RESULTS / "mbpp_clean_kl2_91_99.json",
    ]
    baseline_beta2_raw = total(beta2_41_99)
    baseline_beta2 = total(beta2_41_99, AUDITED_LEAKS)
    update_41_99 = [
        RESULTS / "mbpp_clean_u7_41_50.json",
        RESULTS / "mbpp_clean_u7_51_60.json",
        RESULTS / "mbpp_clean_u7_61_70.json",
        RESULTS / "mbpp_clean_u7_71_80.json",
        RESULTS / "mbpp_clean_u7_81_90.json",
        RESULTS / "mbpp_clean_u7_91_99.json",
    ]
    update = {
        "new": he(RESULTS / "humaneval_kl_update7_s89_holdout.json"),
        "retention": total([
            RESULTS / "kl_update7_s89_mbpp_11_20.json",
            RESULTS / "kl_update7_s89_mbpp_21_25.json",
            RESULTS / "kl_update7_s89_mbpp_26_30.json",
            RESULTS / "kl_update7_s89_mbpp_31_35.json",
            RESULTS / "kl_update7_s89_mbpp_36_40.json",
        ]),
        "clean_41_70": total([
            RESULTS / "mbpp_clean_u7_41_50.json",
            RESULTS / "mbpp_clean_u7_51_60.json",
            RESULTS / "mbpp_clean_u7_61_70.json",
        ], AUDITED_LEAKS),
        "clean_41_70_raw": total([
            RESULTS / "mbpp_clean_u7_41_50.json",
            RESULTS / "mbpp_clean_u7_51_60.json",
            RESULTS / "mbpp_clean_u7_61_70.json",
        ]),
        "clean_41_99": total(update_41_99, AUDITED_LEAKS),
        "clean_41_99_raw": total(update_41_99),
    }
    complete = {
        "human_eval_50": update["new"]["total"] == 50,
        "standard_mbpp_30": update["retention"]["total"] == 30,
        "clean_41_70": update["clean_41_70"]["total"] == 28,
        "clean_41_99_parent": parent["clean_41_99"]["total"] == 57,
        "clean_41_99_update": update["clean_41_99"]["total"] == 57,
    }
    gate = {
        "new_must_exceed": parent["new"]["passed"],
        "standard_retention_min": parent["retention"]["passed"],
        "clean_41_70_min": parent["clean_41_70"]["passed"],
        "clean_41_99_min": parent["clean_41_99"]["passed"],
        "complete": complete,
        "passed": (all(complete.values())
                   and update["new"]["passed"] > parent["new"]["passed"]
                   and update["retention"]["passed"]
                   >= parent["retention"]["passed"]
                   and update["clean_41_70"]["passed"]
                   >= parent["clean_41_70"]["passed"]
                   and update["clean_41_99"]["passed"]
                   >= parent["clean_41_99"]["passed"]),
    }
    report = {
        "experiment": "humaneval-kl-update7-s89-replication",
        "method": "same update6 data and recipe, seed 89; verified "
                  "self-generated HumanEval 100-163 + MBPP 100-119 replay, "
                  "10 steps, KL beta 2.0, rank 32, lr 3e-6",
        "data_disjointness": {
            "humaneval_holdout": "50-99",
            "standard_mbpp_retention": "11-40",
            "clean_mbpp_retention": "41-99 raw (59); corrected excludes "
                                    "audited leaks mbpp_49 and mbpp_67 (57)",
            "mbpp_replay": "100-119",
            "overlap": "none in the corrected 57-task slice; the raw 59 "
                       "contains two audited code leaks",
        },
        "clean_audit": {
            "audited_leaks": list(AUDITED_LEAKS),
            "definition": "raw 41-99 is 59 tasks; corrected excludes the "
                          "audited leaked solutions mbpp_49 and mbpp_67",
        },
        "parent": parent,
        "baseline_beta2_clean_41_99": baseline_beta2,
        "baseline_beta2_clean_41_99_raw": baseline_beta2_raw,
        "training_rows": {
            "total": 34,
            "verified_selfgen": 14,
            "usable_at_seq_512": 28,
            "note": "both seeds report 28/34 usable; six long rows are "
                    "dropped by the trainer",
        },
        "update": update,
        "gate": gate,
        "verdict": "candidate" if gate["passed"] else "rejected",
    }
    out = RESULTS / "continual_kl_update7_s89_replication.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
