"""Compare continual-learning variants on new-skill and retention gates."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"


def rate(rows: list[dict]) -> dict:
    passed = sum(bool(row.get("success")) for row in rows)
    return {"passed": passed, "total": len(rows)}


def he_slice(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = [row for row in data["results"]
            if row["task_id"] in {f"HumanEval/{i}" for i in range(50, 60)}]
    return rate(rows)


def mbpp_slice(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    ids = {f"mbpp_{i}" for i in range(11, 21)}
    rows = [row for row in data.get("mbpp") or []
            if row.get("name") in ids]
    return rate(rows)


def main() -> int:
    baseline_he = he_slice(RESULTS / "humaneval_filefix_s23_100.json")
    baseline_mbpp = mbpp_slice(
        RESULTS / "pipeline_15b_lora_v2_s23_ood_a.json")
    variants = {
        "canonical_no_replay": {
            "new": he_slice(RESULTS / "humaneval_continual_holdout.json"),
            "retention": mbpp_slice(
                RESULTS / "continual_mbpp_retention.json"),
        },
        "replay_30": {
            "new": he_slice(
                RESULTS / "humaneval_continual_replay_holdout.json"),
            "retention": mbpp_slice(
                RESULTS / "continual_replay_mbpp_retention.json"),
        },
        "replay_60": {
            "new": he_slice(
                RESULTS / "humaneval_continual_replay2_holdout.json"),
            "retention": mbpp_slice(
                RESULTS / "continual_replay2_mbpp_retention.json"),
        },
    }
    passed = []
    for name, row in variants.items():
        ok = (row["new"]["passed"] >= baseline_he["passed"]
              and row["retention"]["passed"] >= baseline_mbpp["passed"])
        row["passed"] = ok
        if ok:
            passed.append(name)
    report = {
        "experiment": "humaneval-continual-v2",
        "baseline": {"new": baseline_he, "retention": baseline_mbpp},
        "variants": variants,
        "gate": {
            "new_min": baseline_he["passed"],
            "retention_min": baseline_mbpp["passed"],
            "passed": bool(passed),
            "passing": passed,
        },
        "verdict": "rejected" if not passed else "candidate",
        "notes": [
            "New skill: HumanEval 50-59, independent pytest.",
            "Retention: MBPP 11-20, independent pytest.",
            "replay_30/60 mix verified self-generated HumanEval 0-19 with "
            "old MBPP file-fix rows.",
        ],
    }
    out = RESULTS / "continual_learning_v2.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
