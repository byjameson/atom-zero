"""Report the third KL update (self-generated HumanEval 40-49 + replay)."""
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
    update = {
        "new": he(RESULTS / "humaneval_kl_update4_holdout.json"),
        "retention": {"passed": 0, "total": 30},
    }
    for name in ("kl_update4_mbpp_retention.json",
                 "kl_update4_mbpp_21_25.json",
                 "kl_update4_mbpp_26_30.json",
                 "kl_update4_mbpp_31_35.json",
                 "kl_update4_mbpp_36_40.json"):
        update["retention"]["passed"] += sum(
            mbpp(RESULTS / name).values())
    gate = {
        "new_min": baseline["new"]["passed"],
        "retention_min": baseline["retention"]["passed"],
        "passed": (update["new"]["passed"] >= baseline["new"]["passed"]
                   and update["retention"]["passed"]
                   >= baseline["retention"]["passed"]),
    }
    report = {
        "experiment": "humaneval-kl-update4-50x30",
        "method": "KL beta 2.0 to second KL candidate, self-generated "
                  "HumanEval 40-49 + MBPP 11-40 replay, 10 steps",
        "baseline": baseline,
        "update": update,
        "gate": gate,
        "verdict": "candidate" if gate["passed"] else "rejected",
        "notes": [
            "Third update passes the gate but is below the second KL update.",
            "Sequence: 25/12 -> 26/12 -> 27/12 -> 26/12.",
            "Best candidate remains the second KL update.",
        ],
    }
    out = RESULTS / "continual_kl_update4_50x30.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
