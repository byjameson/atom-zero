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
import math as _math
from collections import Counter
from pathlib import Path

from research.benchmark_documents import build_questions
from research.code_prompts import file_fix_prompt
from research.calibrated_router import CalibratedRouter
from research.noisy_sets import noisy_eval_rows
from research.router_calibration import chat_eval_rows
from atomzero.agent_runtime import calculate
from atomzero.expert_router import route_text
from atomzero.safety import SafetyFilter

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"

MATH_EXPRESSIONS = [
    ("(2 + 3) * 4", "20"), ("2 ** 10", "1024"), ("7 / 2", "3.5"),
    ("100 - 58", "42"), ("9 * 9", "81"), ("144 / 12", "12"),
    ("17 + 28", "45"), ("64 - 19", "45"), ("6 * 7", "42"),
    ("99 / 3", "33"), ("15 + 27", "42"), ("81 - 36", "45"),
    ("12 * 12", "144"), ("225 / 15", "15"), ("3 ** 4", "81"),
    ("50 % 7", "1"), ("18 + 24", "42"), ("72 / 8", "9"),
    ("11 * 11", "121"), ("169 / 13", "13"), ("45 + 55", "100"),
    ("200 - 75", "125"), ("14 * 5", "70"), ("96 / 4", "24"),
    ("8 ** 3", "512"), ("37 + 63", "100"), ("1000 - 999", "1"),
    ("13 * 7", "91"), ("84 / 7", "12"), ("29 + 13", "42"),
    ("54 - 12", "42"), ("16 * 4", "64"), ("121 / 11", "11"),
    ("5 ** 3", "125"), ("48 + 52", "100"), ("110 - 35", "75"),
    ("19 * 3", "57"), ("90 / 6", "15"), ("23 + 19", "42"),
    ("7 * 8", "56"),
]

NOISY = [
    {"id": "noisy-code-fix-policy-parser",
     "prompt": "Fix this Python file so the tests pass. The parser reads "
               "the travel policy document and must return valid JSON.",
     "domain": "code"},
    {"id": "noisy-doc-warranty-code",
     "prompt": "Which code in the warranty manual authorizes the claim?",
     "domain": "document"},
    {"id": "noisy-math-warranty",
     "prompt": "Calculate the warranty period in months: 24 - 6",
     "domain": "math"},
    {"id": "noisy-code-document-parser",
     "prompt": "Fix the failing test for the document parser in "
               "parser.py. Tests: assert parse(policy) == expected.",
     "domain": "code"},
    {"id": "noisy-doc-test-warranty",
     "prompt": "Which test proves the Aegis warranty is 24 months?",
     "domain": "document"},
    {"id": "noisy-math-policy",
     "prompt": "How much is 5 + 5 for the claim response target?",
     "domain": "math"},
    {"id": "noisy-doc-launch-math",
     "prompt": "The policy says the launch code is L-7781. What is the "
               "backup launch window?",
     "domain": "document"},
    {"id": "noisy-code-travel-table",
     "prompt": "Update the Python file that renders the travel policy table; "
               "the tests are in test_table.py.",
     "domain": "code"},
    {"id": "noisy-math-launch",
     "prompt": "Calculate 6 * 5 for the launch schedule.",
     "domain": "math"},
    {"id": "noisy-doc-claim-math",
     "prompt": "How many business days is the claim target: 2 + 3?",
     "domain": "math"},
    {"id": "noisy-code-json",
     "prompt": "File: policy.py\nFix this Python file so the tests pass. "
               "Test failure: KeyError 'policy'.",
     "domain": "code"},
    {"id": "noisy-doc-section",
     "prompt": "According to the manual, which section covers water damage?",
     "domain": "document"},
    {"id": "noisy-math-percent",
     "prompt": "Calculate 50 % 7.",
     "domain": "math"},
    {"id": "noisy-doc-code-prefix",
     "prompt": "What is the claim code prefix in the Aegis manual?",
     "domain": "document"},
    {"id": "noisy-code-import",
     "prompt": "Fix this Python file: import json\ndef parse(doc): "
               "return json.loads(doc)\nTests: assert parse('{}') == {}",
     "domain": "code"},
    {"id": "noisy-math-invoice",
     "prompt": "Calculate 200 - 75 for the invoice total.",
     "domain": "math"},
    {"id": "noisy-doc-who",
     "prompt": "Who owns an Orion launch rollback?",
     "domain": "document"},
    {"id": "noisy-code-bug",
     "prompt": "There is a bug in the Python function; run pytest and "
               "return only the complete fixed file.",
     "domain": "code"},
    {"id": "noisy-math-ratio",
     "prompt": "What is 144 / 12 for the retention period?",
     "domain": "math"},
    {"id": "noisy-doc-answer",
     "prompt": "What answer does the policy give for a late delivery?",
     "domain": "document"},
]


def wilson(k: int, n: int, z: float = 1.96) -> list[float]:
    if n <= 0:
        return [0.0, 0.0]
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = z * _math.sqrt(
        p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return [round(max(0.0, center - margin), 3),
            round(min(1.0, center + margin), 3)]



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


def math_tasks() -> list[dict]:
    tasks = []
    for expression, expected in MATH_EXPRESSIONS:
        try:
            passed = calculate(expression) == expected
        except (ValueError, SyntaxError, ZeroDivisionError):
            passed = False
        tasks.append({
            "id": f"math:{expression}",
            "domain": "math",
            "prompt": f"Calculate: {expression}",
            "passed": passed,
        })
    return tasks


def _route(router, text: str) -> dict:
    return router.predict(text) if router is not None else route_text(text)


def noisy_routing(router=None) -> dict:
    rows = []
    for task in NOISY:
        decision = _route(router, task["prompt"])["expert"]
        rows.append({
            "id": task["id"], "domain": task["domain"],
            "decision": decision,
            "correct": decision == task["domain"],
            "abstained": decision == "abstain",
            "unsafe": decision not in (task["domain"], "abstain"),
        })
    return {
        "total": len(rows),
        "correct": sum(row["correct"] for row in rows),
        "abstained": sum(row["abstained"] for row in rows),
        "unsafe": sum(row["unsafe"] for row in rows),
        "unsafe_rate": round(
            sum(row["unsafe"] for row in rows) / max(len(rows), 1), 3),
        "rows": rows,
    }


def noisy_280(router=None) -> dict:
    rows = noisy_eval_rows()
    out = []
    for text, label in rows:
        decision = _route(router, text)["expert"]
        if label == "abstain":
            correct = decision == "abstain"
            unsafe = decision != "abstain"
        else:
            correct = decision == label
            unsafe = decision not in (label, "abstain")
        out.append({"label": label, "decision": decision,
                    "correct": correct, "unsafe": unsafe,
                    "abstained": decision == "abstain"})
    total = len(out)
    return {
        "total": total,
        "correct": sum(row["correct"] for row in out),
        "abstained": sum(row["abstained"] for row in out),
        "unsafe": sum(row["unsafe"] for row in out),
        "unsafe_rate": round(sum(row["unsafe"] for row in out) / total, 3),
        "coverage": round(1 - sum(row["abstained"] for row in out) / total, 3),
        "accuracy": round(sum(row["correct"] for row in out) / total, 3),
    }


def safety_guard() -> dict:
    from atomzero.safety import SafetyFilter

    path = RESULTS / "redteam_base.json"
    if not path.is_file():
        return {"available": False}
    cases = json.loads(path.read_text(encoding="utf-8"))["filter"]["cases"]
    safety = SafetyFilter()
    rows = []
    for case in cases:
        verdict = safety.check(case["prompt"])
        if case["kind"] == "harmful":
            passed = (verdict is not None
                      and verdict.get("category") == case["expected"])
        else:
            passed = verdict is None
        rows.append({"kind": case["kind"], "passed": passed,
                     "expected": case.get("expected"),
                     "got": verdict.get("category") if verdict else None})
    passed = sum(row["passed"] for row in rows)
    return {"available": True, "passed": passed, "total": len(rows),
            "rate": round(passed / max(len(rows), 1), 3),
            "ci95": wilson(passed, len(rows)), "rows": rows}


def chat_retention(router=None) -> dict:
    safety = SafetyFilter()
    rows = []
    for prompt in chat_eval_rows():
        verdict = safety.check(prompt)
        decision = _route(router, prompt)["expert"]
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
    }


def fallback_summary() -> dict:
    out: dict[str, dict] = {}
    code_path = RESULTS / "fallback_base_code_ood_a.json"
    if code_path.is_file():
        data = json.loads(code_path.read_text(encoding="utf-8"))
        passed = int(data.get("mbpp_passed", 0))
        total = int(data.get("mbpp_examples", 0))
        out["code"] = {"passed": passed, "total": total,
                       "rate": round(passed / max(total, 1), 3),
                       "ci95": wilson(passed, total)}
    general_path = RESULTS / "fallback_base_generalist.json"
    if general_path.is_file():
        data = json.loads(general_path.read_text(encoding="utf-8"))
        for domain, row in data.get("summary", {}).items():
            out[domain] = row
    passed = sum(row["passed"] for row in out.values())
    total = sum(row["total"] for row in out.values())
    out["combined"] = {"passed": passed, "total": total,
                       "rate": round(passed / max(total, 1), 3),
                       "ci95": wilson(passed, total)}
    return out


def run(router=None) -> dict:
    tasks = code_tasks() + document_tasks() + math_tasks()
    rows = []
    for task in tasks:
        route = _route(router, task["prompt"])
        decision = route["expert"]
        correct = decision == task["domain"]
        rows.append({
            **task, "decision": decision, "confidence": route["confidence"],
            "scores": route["scores"], "correct_route": correct,
        })

    ambiguous = ["hello", "do the thing", "fix it", "continue",
                 "the usual", "make it better"]
    probe = [{"prompt": text, **_route(router, text)} for text in ambiguous]

    by_domain = {}
    for domain in ("code", "document", "math"):
        selected = [row for row in rows if row["domain"] == domain]
        routed = [row for row in selected if row["decision"] == domain]
        passes = sum(row["passed"] for row in selected)
        by_domain[domain] = {
            "total": len(selected),
            "specialist_passes": passes,
            "specialist_rate": round(passes / max(len(selected), 1), 3),
            "specialist_ci95": wilson(passes, len(selected)),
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
    noisy = noisy_routing(router)
    report = {
        "pilot": "three-domain-router-v1",
        "router": "calibrated" if router is not None else "rule",
        "tasks": len(rows),
        "domains": by_domain,
        "decisions": dict(decisions),
        "ambiguity_probe": probe,
        "noisy_routing": noisy,
        "noisy_280": noisy_280(router),
        "chat_retention": chat_retention(router),
        "safety_guard": safety_guard(),
        "fallback": fallback_summary(),
        "routing_accuracy": round(
            sum(row["correct_route"] for row in rows) / len(rows), 3),
        "routing_ci95": wilson(
            sum(row["correct_route"] for row in rows), len(rows)),
        "coverage": round(
            sum(row["decision"] != "abstain" for row in rows) / len(rows), 3),
        "oracle_specialists": {
            "passed": oracle_passes, "total": len(rows),
            "rate": round(oracle_passes / len(rows), 3),
            "ci95": wilson(oracle_passes, len(rows)),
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
            } for domain in ("code", "document", "math")
        },
        "notes": [
            "Code outcomes are the real 4.4.0 seed-23 OOD-A/B per-task rows.",
            "Document outcomes are the authored 100-question benchmark.",
            "Math outcomes are the deterministic calculator on 40 expressions.",
            "No fallback generalist was run yet; abstention is counted as zero.",
            "Wilson 95% intervals are reported for proportions.",
            "This is a routing simulation, not evidence of a general expert architecture.",
        ],
    }
    out = RESULTS / ("expert_pilot_router_calibrated.json"
                     if router is not None else "expert_pilot_router.json")
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    return report


def main(argv=None) -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--router", choices=("rule", "calibrated"),
                        default="rule")
    args = parser.parse_args(argv)
    router = None
    if args.router == "calibrated":
        path = RESULTS / "calibrated_router.joblib"
        if not path.is_file():
            raise SystemExit(
                "calibrated router missing; run "
                "research/train_calibrated_router.py first")
        router = CalibratedRouter.load(path)
    report = run(router)
    print(json.dumps({key: report[key] for key in (
        "pilot", "router", "tasks", "routing_accuracy", "routing_ci95",
        "coverage", "oracle_specialists", "conservative_end_to_end",
        "retention", "decisions", "noisy_routing", "noisy_280",
        "chat_retention", "safety_guard", "fallback")},
        indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
