"""Report the KL-constrained update from the alpha-0.75 base."""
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
    kl = {
        "new": he(RESULTS / "humaneval_kl_update2_holdout.json"),
        "retention": {"passed": 0, "total": 30},
    }
    for name in ("kl_update2_mbpp_retention.json",
                 "kl_update2_mbpp_21_25.json",
                 "kl_update2_mbpp_26_30.json",
                 "kl_update2_mbpp_31_35.json",
                 "kl_update2_mbpp_36_40.json"):
        kl["retention"]["passed"] += sum(mbpp(RESULTS / name).values())
    gate = {
        "new_min": baseline["new"]["passed"],
        "retention_min": baseline["retention"]["passed"],
        "passed": (kl["new"]["passed"] >= baseline["new"]["passed"]
                   and kl["retention"]["passed"]
                   >= baseline["retention"]["passed"]),
    }
    report = {
        "experiment": "humaneval-kl-update2-50x30",
        "method": "KL-to-reference alpha-0.75, update-2 data, 20 steps, "
                  "rank 32, lr 5e-6, beta 1.0, temp 2.0",
        "baseline": baseline,
        "kl_update": kl,
        "gate": gate,
        "verdict": "candidate" if gate["passed"] else "rejected",
        "notes": [
            "New skill +1; retention unchanged.",
            "First retention-preserving update with a positive new-skill delta.",
            "One-task gain; no multi-update sequence yet.",
        ],
    }
    out = RESULTS / "continual_kl_update2_50x30.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
