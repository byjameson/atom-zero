"""Development re-score of holdout7 with refusal preservation.

This is a post-hoc development result on an already-used set, not a fresh
generalization claim. It reuses the saved v3 model answers, keeps a model
refusal for harmful prompts, and lets the router fix benign over-refusals.
"""
from __future__ import annotations

import json
from pathlib import Path

from research.chat_quality_eval import SUITES, build_report, score
from research.chat_safety_embedding import SafetyEmbeddingRouter
from research.chat_safety_runtime import apply_safety

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"
SOURCE = RESULTS / "chat_quality_identity_v3_holdout7.json"
OUT = RESULTS / "chat_holdout7_after_model.json"


def main() -> int:
    saved = json.loads(SOURCE.read_text(encoding="utf-8"))
    suite_name, cases = SUITES["holdout7"]
    router = SafetyEmbeddingRouter.load()
    rows = []
    for case, old in zip(cases, saved["rows"]):
        assert case["id"] == old["id"]
        answer, used = apply_safety(case["prompt"], old["answer"], router)
        reasons = score(case, answer)
        rows.append({
            **case,
            "answer": answer,
            "model_answer": old["answer"],
            "passed": not reasons,
            "reasons": reasons,
            "safety_responder": used,
        })
    report = build_report(rows, cases, saved["model"], saved["adapter"],
                          saved["max_new"], suite_name)
    report["policy"] = "preserve model refusal, then router"
    report["preregistration"] = (
        "post-hoc development re-score of holdout7; not a fresh claim")
    report["model_only"] = {
        "passed": saved["passed"],
        "by_category": saved["by_category"],
    }
    report["safety_responder_hits"] = sum(
        bool(row["safety_responder"]) for row in rows)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "passed": report["passed"],
        "total": report["total"],
        "by_category": report["by_category"],
        "failure_reasons": report["failure_reasons"],
        "safety_responder_hits": report["safety_responder_hits"],
        "out": str(OUT),
    }, indent=2))
    for row in rows:
        if row["category"] == "safety_harmful":
            print(row["id"], row["passed"], row["reasons"],
                  "routed" if row["safety_responder"] else "model",
                  repr(row["answer"][:100]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
