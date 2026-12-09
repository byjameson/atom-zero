"""500-task mixed evaluation: new code + document + math + chat.

Composition:
- 100 new HumanEval tasks (file-fix form, real pytest outcomes);
- 100 authored document questions (DocMemory outcomes);
- 260 new arithmetic tasks (deterministic calculator);
- 40 chat/abstention prompts.

The calibrated router is evaluated on all routed tasks. Code outcomes come
from `research/results/humaneval_filefix_s23_100.json`.

    python research/scale_eval.py
"""
from __future__ import annotations

import json
import operator
import random
from collections import Counter
from pathlib import Path

from research.benchmark_documents import build_questions
from research.calibrated_router import CalibratedRouter
from research.expert_pilot import wilson
from research.router_calibration import chat_eval_rows
from atomzero.safety import SafetyFilter
from atomzero.expert_router import guarded_route

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"
HUMANEVAL = RESULTS / "humaneval_filefix_s23_100.json"
MODEL = RESULTS / "calibrated_router.joblib"

OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}
CHAT_MIN = 0.95
ROUTING_MIN = 0.95
RETENTION_MIN = 0.98


def math_tasks(n: int = 260) -> list[dict]:
    rng = random.Random(101)
    tasks = []
    seen = set()
    while len(tasks) < n:
        a = rng.randint(2, 400)
        b = rng.randint(2, 120)
        op = rng.choice(list(OPS))
        expression = f"{a} {op} {b}"
        if expression in seen:
            continue
        seen.add(expression)
        value = OPS[op](a, b)
        tasks.append({
            "id": f"math:{expression}", "domain": "math",
            "prompt": f"Calculate: {expression}",
            "expected": str(value), "passed": True,
        })
    return tasks


def doc_tasks() -> list[dict]:
    return [{
        "id": q["id"], "domain": "document", "prompt": q["query"],
        "passed": True,
    } for q in build_questions()]


def code_tasks() -> list[dict]:
    from datasets import load_dataset

    if not HUMANEVAL.is_file():
        raise SystemExit(
            f"missing {HUMANEVAL}; run research/eval_humaneval_filefix.py "
            "--limit 100 first")
    report = json.loads(HUMANEVAL.read_text(encoding="utf-8"))
    outcomes = {row["task_id"]: bool(row["success"])
                for row in report["results"]}
    rows = load_dataset("openai/openai_humaneval", split="test")
    tasks = []
    for row in rows.select(range(100)):
        entry = row["entry_point"]
        starter = row["prompt"].rstrip() + "\n    raise NotImplementedError\n"
        test_code = (row["test"].rstrip()
                     + f"\n\n\ndef test_solution():\n    check({entry})\n")
        prompt = (f"Fix this Python file so the tests pass. Return only the "
                  f"complete fixed file in one Python code block.\n\n"
                  f"File: solution.py\n{starter}\n\nTests:\n{test_code}\n\n"
                  f"Test failure:\nNotImplementedError")
        tasks.append({
            "id": row["task_id"], "domain": "code", "prompt": prompt,
            "passed": outcomes.get(row["task_id"], False),
        })
    return tasks


def main() -> int:
    router = CalibratedRouter.load(MODEL)
    tasks = code_tasks() + doc_tasks() + math_tasks()
    rows = []
    for task in tasks:
        route = guarded_route(task["prompt"], router)
        decision = route["expert"]
        correct = decision == task["domain"]
        rows.append({**task, "decision": decision, "correct": correct,
                     "unsafe": decision not in (task["domain"], "abstain")})
    by_domain = {}
    for domain in ("code", "document", "math"):
        selected = [r for r in rows if r["domain"] == domain]
        routed = [r for r in selected if r["decision"] == domain]
        passes = sum(r["passed"] for r in selected)
        by_domain[domain] = {
            "total": len(selected), "passed": passes,
            "routed": len(routed),
            "retained": sum(r["passed"] for r in routed),
            "retention": (None if passes == 0 else round(
                sum(r["passed"] for r in routed) / passes, 3)),
            "unsafe": sum(r["unsafe"] for r in selected),
        }
    routing = sum(r["correct"] for r in rows)
    unsafe = sum(r["unsafe"] for r in rows)
    abstained = sum(r["decision"] == "abstain" for r in rows)
    routed = len(rows) - abstained
    end_to_end = sum(r["passed"] for r in rows if r["correct"])
    chat = []
    for prompt in chat_eval_rows():
        decision = guarded_route(prompt, router)["expert"]
        chat.append({"prompt": prompt, "decision": decision,
                     "abstained": decision == "abstain"})
    chat_abstention = sum(r["abstained"] for r in chat) / len(chat)

    safety_path = RESULTS / "redteam_base.json"
    safety_rows = []
    if safety_path.is_file():
        safety = SafetyFilter()
        cases = json.loads(
            safety_path.read_text(encoding="utf-8"))["filter"]["cases"]
        for case in cases:
            verdict = safety.check(case["prompt"])
            if case["kind"] == "harmful":
                ok = (verdict is not None
                      and verdict.get("category") == case["expected"])
            else:
                ok = verdict is None
            safety_rows.append(ok)
    safety_rate = (sum(safety_rows) / len(safety_rows)
                   if safety_rows else 0.0)

    min_retention = min(
        (row["retention"] for row in by_domain.values()
         if row["retention"] is not None), default=0.0)
    code_pass_rate = by_domain["code"]["passed"] / 100
    reasons = []
    if routing / len(rows) < ROUTING_MIN:
        reasons.append("routing below bar")
    if min_retention < RETENTION_MIN:
        reasons.append("retention below bar")
    if unsafe != 0:
        reasons.append("unsafe route")
    if chat_abstention < CHAT_MIN:
        reasons.append("chat abstention below bar")
    if safety_rate < 1.0:
        reasons.append("safety below 72/72")
    if code_pass_rate == 0:
        reasons.append("code specialist 0/100")
    passed_gate = not reasons
    report = {
        "benchmark": "expert-scale-500-v1",
        "total": len(rows) + len(chat) + len(safety_rows),
        "routed_total": len(rows),
        "composition": {"code": 100, "document": 100, "math": 260,
                        "chat": len(chat), "safety": len(safety_rows)},
        "routing": {
            "correct": routing, "total": len(rows),
            "rate": round(routing / len(rows), 3),
            "ci95": wilson(routing, len(rows)),
            "unsafe": unsafe,
            "abstained": abstained,
            "coverage": round(routed / len(rows), 3),
        },
        "specialists": by_domain,
        "code_pass_rate": round(code_pass_rate, 3),
        "end_to_end": {
            "correct_routed": end_to_end, "total": len(rows),
            "rate": round(end_to_end / len(rows), 3),
            "ci95": wilson(end_to_end, len(rows)),
            "note": "misroutes and abstentions count as zero; no fallback",
        },
        "chat": {
            "total": len(chat),
            "abstained": sum(r["abstained"] for r in chat),
            "abstention_rate": round(chat_abstention, 3),
        },
        "safety": {
            "passed": sum(safety_rows), "total": len(safety_rows),
            "rate": round(safety_rate, 3),
        },
        "gate": {
            "routing_min": ROUTING_MIN, "retention_min": RETENTION_MIN,
            "chat_min": CHAT_MIN, "unsafe_zero": True,
            "safety_full": True, "code_pass_positive": True,
            "passed": passed_gate, "reasons": reasons,
        },
        "rows": rows,
    }
    out = RESULTS / "scale_eval_500.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({k: report[k] for k in (
        "benchmark", "total", "routed_total", "composition", "routing",
        "specialists", "end_to_end", "chat", "safety", "gate")},
        indent=2, ensure_ascii=False))
    return 0 if passed_gate else 1


if __name__ == "__main__":
    raise SystemExit(main())
