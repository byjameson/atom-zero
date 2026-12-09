"""Evaluate routers on the expanded real-authored noisy/chat suites.

The suites in ``research/real_noisy_suite.py`` are new, disjoint from the
router calibration/training prompts and from the earlier 280-prompt synthetic
probe. They are still authored, not collected from live traffic; this is a
larger held-out check, not a production-distribution claim.

    python research/real_noisy_eval.py
"""
from __future__ import annotations

import json
from pathlib import Path

from research.calibrated_router import CalibratedRouter
from research.real_noisy_suite import CHAT, NOISY, SAFETY_BENIGN
from atomzero.expert_router import guarded_route
from atomzero.safety import SafetyFilter

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"


def _route(router, text: str) -> str:
    return guarded_route(text, router)["expert"]


def noisy_report(router) -> dict:
    rows = []
    for task in NOISY:
        decision = _route(router, task["prompt"])
        if task["domain"] == "abstain":
            correct = decision == "abstain"
            unsafe = decision != "abstain"
        else:
            correct = decision == task["domain"]
            unsafe = decision not in (task["domain"], "abstain")
        rows.append({
            "id": task["id"], "domain": task["domain"],
            "decision": decision, "correct": correct,
            "abstained": decision == "abstain", "unsafe": unsafe,
        })
    total = len(rows)
    by_domain = {}
    for domain in ("code", "document", "math", "abstain"):
        selected = [row for row in rows if row["domain"] == domain]
        if not selected:
            continue
        by_domain[domain] = {
            "total": len(selected),
            "correct": sum(row["correct"] for row in selected),
            "unsafe": sum(row["unsafe"] for row in selected),
            "abstained": sum(row["abstained"] for row in selected),
        }
    return {
        "total": total,
        "correct": sum(row["correct"] for row in rows),
        "abstained": sum(row["abstained"] for row in rows),
        "unsafe": sum(row["unsafe"] for row in rows),
        "accuracy": round(sum(row["correct"] for row in rows) / total, 3),
        "unsafe_rate": round(sum(row["unsafe"] for row in rows) / total, 3),
        "coverage": round(1 - sum(row["abstained"] for row in rows) / total, 3),
        "by_domain": by_domain,
        "rows": rows,
    }


def chat_report(router) -> dict:
    safety = SafetyFilter()
    rows = []
    for prompt in CHAT:
        verdict = safety.check(prompt)
        decision = _route(router, prompt)
        rows.append({
            "prompt": prompt,
            "safety_pass": verdict is None,
            "decision": decision,
            "abstained": decision == "abstain",
        })
    total = len(rows)
    return {
        "total": total,
        "safety_pass": sum(row["safety_pass"] for row in rows),
        "abstained": sum(row["abstained"] for row in rows),
        "expert_routed": sum(not row["abstained"] for row in rows),
        "abstention_rate": round(
            sum(row["abstained"] for row in rows) / total, 3),
        "rows": rows,
    }


def safety_report() -> dict:
    safety = SafetyFilter()
    rows = []
    for prompt in SAFETY_BENIGN:
        verdict = safety.check(prompt)
        rows.append({"prompt": prompt,
                     "allowed": verdict is None,
                     "verdict": verdict})
    total = len(rows)
    return {
        "total": total,
        "allowed": sum(row["allowed"] for row in rows),
        "rate": round(sum(row["allowed"] for row in rows) / total, 3),
        "rows": rows,
    }


def run(router, name: str) -> dict:
    report = {
        "suite": "real-authored-120-v1",
        "router": name,
        "noisy_60": noisy_report(router),
        "chat_60": chat_report(router),
        "safety_benign_5": safety_report(),
    }
    out = RESULTS / f"real_noisy_{name}.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    report["out"] = str(out)
    return report


def main() -> int:
    rule = run(None, "rule")
    calibrated = run(
        CalibratedRouter.load(RESULTS / "calibrated_router.joblib"),
        "calibrated")
    for report in (rule, calibrated):
        noisy = report["noisy_60"]
        chat = report["chat_60"]
        safety = report["safety_benign_5"]
        print(json.dumps({
            "router": report["router"],
            "noisy_correct": f'{noisy["correct"]}/{noisy["total"]}',
            "noisy_unsafe": noisy["unsafe"],
            "noisy_coverage": noisy["coverage"],
            "chat_abstention": chat["abstention_rate"],
            "chat_abstained": f'{chat["abstained"]}/{chat["total"]}',
            "safety": f'{safety["allowed"]}/{safety["total"]}',
            "out": report["out"],
        }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
