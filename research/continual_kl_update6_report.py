"""Report the fifth KL update (verified self-generated HE 100-163 + replay).

Promotion requires all three:
- HumanEval 50-99 strictly above the parent's 27/50;
- standard MBPP 11-40 retention at least 12/30;
- clean MBPP 41-70 retention at least the parent's clean baseline.

The raw clean slice is 30 tasks. Two audited leaked tasks (mbpp_49 and mbpp_67)
are excluded from the corrected 28-task score; the gate uses the corrected
score.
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


def total(paths: list[Path], exclude: tuple[str, ...] = ()) -> dict:
    values: dict[str, bool] = {}
    for path in paths:
        values.update(mbpp(path))
    if exclude:
        values = {name: success for name, success in values.items()
                  if name not in exclude}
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
    clean_base_paths = [
        RESULTS / "mbpp_clean_base_41_50.json",
        RESULTS / "mbpp_clean_base_51_60.json",
        RESULTS / "mbpp_clean_base_61_70.json",
    ]
    clean_parent_paths = [
        RESULTS / "mbpp_clean_kl2_41_50.json",
        RESULTS / "mbpp_clean_kl2_51_60.json",
        RESULTS / "mbpp_clean_kl2_61_70.json",
    ]
    clean_update_paths = [
        RESULTS / "mbpp_clean_u6_41_50.json",
        RESULTS / "mbpp_clean_u6_51_60.json",
        RESULTS / "mbpp_clean_u6_61_70.json",
    ]
    audited_leaks = ("mbpp_49", "mbpp_67")
    clean_base_raw = total(clean_base_paths)
    clean_parent_raw = total(clean_parent_paths)
    clean_update_raw = total(clean_update_paths)
    clean_base = total(clean_base_paths, audited_leaks)
    clean_parent = total(clean_parent_paths, audited_leaks)
    clean_update = total(clean_update_paths, audited_leaks)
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
            "clean_mbpp_retention": "41-70 raw (30 tasks); corrected excludes "
                                    "audited leaks mbpp_49 and mbpp_67 (28)",
            "mbpp_replay": "100-119",
            "overlap": "none in the corrected 28-task slice; the raw 30 "
                       "contains two audited code leaks",
        },
        "training_rows": {"total": len(train_rows),
                          "verified_selfgen": selfgen},
        "original_baseline": original,
        "parent": parent,
        "update": update,
        "clean_retention": {
            "definition": "raw MBPP 41-70 is 30 tasks; corrected excludes "
                          "the audited leaked solutions mbpp_49 and mbpp_67",
            "audited_leaks": list(audited_leaks),
            "raw": {
                "base": clean_base_raw,
                "parent": clean_parent_raw,
                "update": clean_update_raw,
            },
            "corrected": {
                "base": clean_base,
                "parent": clean_parent,
                "update": clean_update,
            },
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
