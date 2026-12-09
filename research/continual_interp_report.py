"""Report the adapter-interpolation continual-learning candidate."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"


def he(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = [row for row in data["results"]
            if row["task_id"] in {f"HumanEval/{i}" for i in range(50, 60)}]
    passed = sum(bool(row["success"]) for row in rows)
    return {"passed": passed, "total": len(rows)}


def mbpp(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    ids = {f"mbpp_{i}" for i in range(11, 21)}
    rows = [row for row in data.get("mbpp") or []
            if row.get("name") in ids]
    passed = sum(bool(row["success"]) for row in rows)
    return {"passed": passed, "total": len(rows)}


def main() -> int:
    baseline = {
        "new": he(RESULTS / "humaneval_filefix_s23_100.json"),
        "retention": mbpp(RESULTS / "pipeline_15b_lora_v2_s23_ood_a.json"),
    }
    interp = {
        "new": he(RESULTS / "humaneval_interp05_holdout.json"),
        "retention": mbpp(RESULTS / "interp05_mbpp_retention.json"),
    }
    gate = {
        "new_min": baseline["new"]["passed"],
        "retention_min": baseline["retention"]["passed"],
        "passed": (interp["new"]["passed"] >= baseline["new"]["passed"]
                   and interp["retention"]["passed"]
                   >= baseline["retention"]["passed"]),
    }
    report = {
        "experiment": "humaneval-continual-interp-v1",
        "method": "0.5 * baseline rank-32 adapter + 0.5 * exact-replay "
                  "rank-32 adapter",
        "baseline": baseline,
        "interpolated": interp,
        "gate": gate,
        "verdict": "candidate" if gate["passed"] else "rejected",
        "caveats": [
            "10 held-out HumanEval tasks and 10 MBPP tasks only.",
            "Interpolation is a weight-space operation, not an online learner.",
            "No independent multi-update sequence yet.",
        ],
    }
    out = RESULTS / "continual_interp_report.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
