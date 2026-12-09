"""Report the fifth KL update (verified self-generated HE 100-163 + replay).

Promotion requires all three:
- HumanEval 50-99 strictly above the parent's 27/50;
- standard MBPP 11-40 retention at least 12/30;
- clean MBPP 41-70 retention at least the parent's clean baseline.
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
        "new": he(RESULTS / "humaneval_kl_update6_holdout.json"),
        "retention": total([
            RESULTS / "kl_update6_mbpp_11_20.json",
            RESULTS / "kl_update6_mbpp_21_25.json",
            RESULTS / "kl_update6_mbpp_26_30.json",
            RESULTS / "kl_update6_mbpp_31_35.json",
            RESULTS / "kl_update6_mbpp_36_40.json",
        ]),
    }
    clean_base = total([
        RESULTS / "mbpp_clean_base_41_50.json",
        RESULTS / "mbpp_clean_base_51_60.json",
        RESULTS / "mbpp_clean_base_61_70.json",
    ])
    clean_parent = total([
        RESULTS / "mbpp_clean_kl2_41_50.json",
        RESULTS / "mbpp_clean_kl2_51_60.json",
        RESULTS / "mbpp_clean_kl2_61_70.json",
    ])
    clean_update = total([
        RESULTS / "mbpp_clean_u6_41_50.json",
        RESULTS / "mbpp_clean_u6_51_60.json",
        RESULTS / "mbpp_clean_u6_61_70.json",
    ])
    train_path = ROOT / "data" / "continual_update6_v1" / "train.jsonl"
    train_rows = []
    if train_path.is_file():
        train_rows = [json.loads(line) for line in
                      train_path.read_text(encoding="utf-8").splitlines()
                      if line.strip()]
    selfgen = sum(row["source"].startswith("humaneval")
                  for row in train_rows)
    gate = {
        "new_must_exceed": parent["new"]["passed"],
        "standard_retention_min": parent["retention"]["passed"],
        "clean_retention_min": clean_parent["passed"],
        "passed": (update["new"]["passed"] > parent["new"]["passed"]
                   and update["retention"]["passed"]
                   >= parent["retention"]["passed"]
                   and clean_update["passed"] >= clean_parent["passed"]),
    }
    report = {
        "experiment": "humaneval-kl-update6-50x30-clean41x70",
        "method": "KL beta 2.0 to beta-2.0 candidate; verified self-generated "
                  "HumanEval 100-163 + MBPP 100-119 replay, 10 steps, "
                  "rank 32, lr 3e-6, temp 2.0",
        "data_disjointness": {
            "humaneval_holdout": "50-99",
            "humaneval_selfgen": "100-163",
            "standard_mbpp_retention": "11-40",
            "clean_mbpp_retention": "41-70",
            "mbpp_replay": "100-119",
            "overlap": "none",
        },
        "training_rows": {"total": len(train_rows),
                          "verified_selfgen": selfgen},
        "original_baseline": original,
        "parent": parent,
        "update": update,
        "clean_retention": {
            "base": clean_base,
            "parent": clean_parent,
            "update": clean_update,
        },
        "gate": gate,
        "verdict": "candidate" if gate["passed"] else "rejected",
    }
    out = RESULTS / "continual_kl_update6_50x30_clean.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
