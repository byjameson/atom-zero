"""Report the fourth KL update (HumanEval 0-19 + MBPP 100-119 replay).

The gate is deliberately strict: it must beat the beta-2.0 candidate's 27/50
on the HumanEval 50-99 holdout and keep at least 12/30 on MBPP 11-40.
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


def main() -> int:
    original = {
        "new": he(RESULTS / "humaneval_filefix_s23_100.json"),
        "retention": {
            "passed": sum(mbpp(RESULTS / "pipeline_15b_lora_v2_s23_ood_a.json").values()),
            "total": 30,
        },
    }
    parent_report = json.loads(
        (RESULTS / "continual_kl_update3_b2_50x30.json").read_text(
            encoding="utf-8"))
    parent = {
        "new": parent_report["update"]["new"],
        "retention": parent_report["update"]["retention"],
    }
    update = {
        "new": he(RESULTS / "humaneval_kl_update5_holdout.json"),
        "retention": {"passed": 0, "total": 30},
    }
    for name in ("kl_update5_mbpp_11_20.json",
                 "kl_update5_mbpp_21_25.json",
                 "kl_update5_mbpp_26_30.json",
                 "kl_update5_mbpp_31_35.json",
                 "kl_update5_mbpp_36_40.json"):
        path = RESULTS / name
        if path.is_file():
            update["retention"]["passed"] += sum(mbpp(path).values())
    gate = {
        "new_must_exceed": parent["new"]["passed"],
        "retention_min": parent["retention"]["passed"],
        "passed": (update["new"]["passed"] > parent["new"]["passed"]
                   and update["retention"]["passed"]
                   >= parent["retention"]["passed"]),
    }
    report = {
        "experiment": "humaneval-kl-update5-50x30",
        "method": "KL beta 2.0 to second KL candidate (beta-2.0), "
                  "HumanEval 0-19 + MBPP 100-119 clean replay, 10 steps, "
                  "rank 32, lr 3e-6, temp 2.0",
        "data_disjointness": {
            "humaneval_holdout": "50-99",
            "mbpp_retention": "11-40",
            "humaneval_train": "0-19",
            "mbpp_replay": "100-119",
            "overlap": "none",
            "note": "Earlier updates replayed MBPP 0-29, which overlapped "
                    "the 11-40 gate; this update removes that overlap.",
        },
        "original_baseline": original,
        "parent": parent,
        "update": update,
        "gate": gate,
        "verdict": "candidate" if gate["passed"] else "rejected",
    }
    out = RESULTS / "continual_kl_update5_50x30.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
