"""Validate the interpolated adapter on 50 HumanEval + 30 MBPP tasks."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"


def he(path: Path, ids: set[str]) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = [row for row in data["results"] if row["task_id"] in ids]
    passed = sum(bool(row["success"]) for row in rows)
    return {"passed": passed, "total": len(rows)}


def mbpp(path: Path, ids: set[str]) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = [row for row in data.get("mbpp") or []
            if row.get("name") in ids]
    passed = sum(bool(row["success"]) for row in rows)
    return {"passed": passed, "total": len(rows)}


def main() -> int:
    he_ids = {f"HumanEval/{i}" for i in range(50, 100)}
    mbpp_ids = {f"mbpp_{i}" for i in range(11, 41)}
    baseline = {
        "new": he(RESULTS / "humaneval_filefix_s23_100.json", he_ids),
        "retention": mbpp(
            RESULTS / "pipeline_15b_lora_v2_s23_ood_a.json", mbpp_ids),
    }
    interp = {
        "new": he(RESULTS / "humaneval_interp05_50.json", he_ids),
        "retention": mbpp(
            RESULTS / "interp05_mbpp_30.json", mbpp_ids),
    }
    gate = {
        "new_min": baseline["new"]["passed"],
        "retention_min": baseline["retention"]["passed"],
        "passed": (interp["new"]["passed"] >= baseline["new"]["passed"]
                   and interp["retention"]["passed"]
                   >= baseline["retention"]["passed"]),
    }
    report = {
        "experiment": "humaneval-interp-50x30",
        "baseline": baseline,
        "interpolated": interp,
        "gate": gate,
        "verdict": "candidate" if gate["passed"] else "rejected",
        "caveats": [
            "This is a single interpolation candidate, not an online learner.",
            "50 HumanEval and 30 MBPP tasks; no multi-update sequence yet.",
        ],
    }
    out = RESULTS / "continual_interp_50x30.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
