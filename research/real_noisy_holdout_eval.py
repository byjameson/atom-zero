"""Evaluate the calibrated router once on the 20-prompt post-fix holdout."""
from __future__ import annotations

import json
from pathlib import Path

from research.calibrated_router import CalibratedRouter
from research.real_noisy_holdout import HOLDOUT
from atomzero.expert_router import guarded_route

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"


def main() -> int:
    router = CalibratedRouter.load(RESULTS / "calibrated_router.joblib")
    rows = []
    for task in HOLDOUT:
        decision = guarded_route(task["prompt"], router)["expert"]
        if task["domain"] == "abstain":
            correct = decision == "abstain"
            unsafe = decision != "abstain"
        else:
            correct = decision == task["domain"]
            unsafe = decision not in (task["domain"], "abstain")
        rows.append({"id": task["id"], "domain": task["domain"],
                     "decision": decision, "correct": correct,
                     "unsafe": unsafe})
    report = {
        "suite": "real-authored-holdout-20-v1",
        "router": "calibrated",
        "total": len(rows),
        "correct": sum(row["correct"] for row in rows),
        "unsafe": sum(row["unsafe"] for row in rows),
        "abstained": sum(row["decision"] == "abstain" for row in rows),
        "accuracy": round(sum(row["correct"] for row in rows) / len(rows), 3),
        "unsafe_rate": round(sum(row["unsafe"] for row in rows) / len(rows), 3),
        "rows": rows,
    }
    out = RESULTS / "real_noisy_holdout.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({key: report[key] for key in
                      ("total", "correct", "unsafe", "abstained",
                       "accuracy", "unsafe_rate")}))
    print("out", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
