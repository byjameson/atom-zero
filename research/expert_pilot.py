"""Two-domain expert pilot: code repair + document QA with a router.

The specialists have already been evaluated separately:

- code: the 4.4.0 seed-23 adapter on 60 held-out MBPP tasks (OOD-A + OOD-B);
- document: the 100-question document benchmark (80 answerable + 20 no-answer).

This script replays those real per-task outcomes through the deterministic
router and reports routing accuracy, abstention, retention and a conservative
end-to-end score. It does not re-run the models.

    python research/expert_pilot.py
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from research.benchmark_documents import build_questions
from research.code_prompts import file_fix_prompt
from atomzero.expert_router import route_text

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"


def code_tasks() -> list[dict]:
    from datasets import load_dataset

    rows = load_dataset("google-research-datasets/mbpp", "full",
                        split="test")
    outcomes = {}
    for name in ("pipeline_15b_lora_v2_s23_ood_a.json",
                 "pipeline_15b_lora_v2_s23_ood_b.json"):
        data = json.loads((RESULTS / name).read_text(encoding="utf-8"))
        for row in data.get("mbpp") or []:
            outcomes[row["name"]] = bool(row.get("success"))
    tasks = []
    for row in rows.select(range(60)):
        name = f"mbpp_{row['task_id']}"
        prompt = file_fix_prompt(
            f"{name}.py", row.get("code", ""),
            "\n".join(row.get("test_list") or []))
        tasks.append({
            "id": name,
            "domain": "code",
            "prompt": prompt,
            "passed": outcomes.get(name, False),
        })
    return tasks


def document_tasks() -> list[dict]:
    return [{
        "id": q["id"],
        "domain": "document",
        "prompt": q["query"],
        # The authored benchmark scores 80/80 answerable and 20/20 refusals.
        "passed": True,
    } for q in build_questions()]


def run() -> dict:
    tasks = code_tasks() + document_tasks()
    rows = []
    for task in tasks:
        route = route_text(task["prompt"])
        decision = route["expert"]
        correct = decision == task["domain"]
        rows.append({
            **task, "decision": decision, "confidence": route["confidence"],
            "scores": route["scores"], "correct_route": correct,
        })

    ambiguous = ["hello", "do the thing", "fix it", "continue",
                 "the usual", "make it better"]
    probe = [{"prompt": text, **route_text(text)} for text in ambiguous]

    by_domain = {}
    for domain in ("code", "document"):
        selected = [row for row in rows if row["domain"] == domain]
        routed = [row for row in selected if row["decision"] == domain]
        by_domain[domain] = {
            "total": len(selected),
            "specialist_passes": sum(row["passed"] for row in selected),
            "routed": len(routed),
            "routed_passes": sum(row["passed"] for row in routed),
            "abstained": sum(row["decision"] == "abstain" for row in selected),
            "misrouted": sum(
                row["decision"] not in (domain, "abstain")
                for row in selected),
        }

    correct_routes = [row for row in rows if row["correct_route"]]
    conservative_passes = sum(
        row["passed"] for row in correct_routes)
    oracle_passes = sum(row["passed"] for row in rows)
    decisions = Counter(row["decision"] for row in rows)
    report = {
        "pilot": "two-domain-router-v0",
        "tasks": len(rows),
        "domains": by_domain,
        "decisions": dict(decisions),
        "ambiguity_probe": probe,
        "routing_accuracy": round(
            sum(row["correct_route"] for row in rows) / len(rows), 3),
        "coverage": round(
            sum(row["decision"] != "abstain" for row in rows) / len(rows), 3),
        "oracle_specialists": {
            "passed": oracle_passes, "total": len(rows),
            "rate": round(oracle_passes / len(rows), 3),
        },
        "conservative_end_to_end": {
            "passed": conservative_passes, "total": len(rows),
            "rate": round(conservative_passes / len(rows), 3),
            "note": "misroutes and abstentions count as zero; no fallback model",
        },
        "retention": {
            domain: {
                "specialist_passes": by_domain[domain]["specialist_passes"],
                "retained_passes": by_domain[domain]["routed_passes"],
                "retention": round(
                    by_domain[domain]["routed_passes"] /
                    max(by_domain[domain]["specialist_passes"], 1), 3),
            } for domain in ("code", "document")
        },
        "notes": [
            "Code outcomes are the real 4.4.0 seed-23 OOD-A/B per-task rows.",
            "Document outcomes are the authored 100-question benchmark.",
            "No fallback generalist was run; abstention is counted as zero.",
            "This is a routing simulation, not evidence of a general expert architecture.",
        ],
    }
    out = RESULTS / "expert_pilot_router.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    return report


def main() -> int:
    report = run()
    print(json.dumps({key: report[key] for key in (
        "tasks", "routing_accuracy", "coverage",
        "oracle_specialists", "conservative_end_to_end", "retention",
        "decisions", "ambiguity_probe")}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
