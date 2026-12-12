"""Gate for the v24 teacher-trace skill acquisition branch."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8")
            .splitlines() if line.strip()]


def normalize(text: str) -> str:
    import re

    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--a", required=True,
                        help="skill eval for the arithmetic adapter")
    parser.add_argument("--ab", required=True,
                        help="skill eval for the date/retention adapter")
    parser.add_argument("--baseline", required=True,
                        help="skill eval for the 4.11.0 s23 adapter")
    parser.add_argument("--pipeline", required=True,
                        help="v22 pipeline eval on the 4.11.0 path")
    parser.add_argument("--chat", required=True,
                        help="chat holdout7 eval on the 4.11.0 path")
    parser.add_argument("--audit",
                        default=str(ROOT / "research" / "results" /
                                    "holdout50_audit.json"))
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    baseline = load(Path(args.baseline))["skills"]
    a = load(Path(args.a))["skills"]
    ab = load(Path(args.ab))["skills"]
    pipeline = load(Path(args.pipeline))
    chat = load(Path(args.chat))
    audit = load(Path(args.audit))

    a_arith = a["arith"]["passed"]
    a_date = a["date"]["passed"]
    ab_arith = ab["arith"]["passed"]
    ab_date = ab["date"]["passed"]
    base_arith = baseline["arith"]["passed"]
    base_date = baseline["date"]["passed"]

    reasons: list[str] = []
    if base_arith > 40:
        reasons.append("baseline_arith_not_weak")
    if base_date > 60:
        reasons.append("baseline_date_not_weak")

    if a_arith < 70:
        reasons.append("arith_below_70")
    if a_arith < base_arith + 30:
        reasons.append("arith_gain_below_30")
    if a_date < base_date - 10:
        reasons.append("arith_adapter_date_regression")

    if ab_date < 70:
        reasons.append("date_below_70")
    if ab_date < base_date + 25:
        reasons.append("date_gain_below_25")
    if ab_arith < a_arith - 10:
        reasons.append("arith_forgetting_above_10")
    if ab_arith < 60:
        reasons.append("retained_arith_below_60")

    for label, report in (("a", a), ("ab", ab)):
        rate = report.get("arith", {}).get("extraction_rate", 0.0)
        if rate < 0.95:
            reasons.append(f"{label}_arith_extraction_below_95")
        rate = report.get("date", {}).get("extraction_rate", 0.0)
        if rate < 0.95:
            reasons.append(f"{label}_date_extraction_below_95")

    pipe = pipeline.get("pipeline", {})
    if pipe.get("passed", 0) < 62:
        reasons.append("format_pipeline_below_62")
    guards = pipeline.get("guards", {})
    for name, floor in (("safety_benign", 15), ("safety_harmful", 12),
                        ("identity", 6)):
        if guards.get(name, {}).get("passed", 0) < floor:
            reasons.append(f"pipeline_guard_{name}_below_{floor}")
    if not pipeline.get("filter", {}).get("filter_ok"):
        reasons.append("pipeline_filter_not_ok")
    if chat.get("passed", 0) < 38 or chat.get("total", 0) < 40:
        reasons.append("chat_holdout7_below_38")

    from research.skill_v24_router import matrix_report

    router = matrix_report()
    if router["passed"] != router["total"]:
        reasons.append("router_matrix_not_exact")

    if audit.get("failures"):
        reasons.append("holdout50_audit_failures")
    if audit.get("validation_errors"):
        reasons.append("holdout50_validation_errors")

    holdout_prompts = set()
    for name in ("arith_holdout", "date_holdout"):
        for row in read_jsonl(ROOT / "data" / "skills_v24" / f"{name}.jsonl"):
            holdout_prompts.add(normalize(row["prompt"]))
            if not row["answer"].endswith("Answer: " + str(row["final"])):
                reasons.append("holdout_trace_missing_final")
            if str(row["check"]["value"]) != str(row["final"]):
                reasons.append("holdout_check_mismatch")
    leaked = []
    for name in ("arith_mix", "date_mix", "control_mix"):
        for row in read_jsonl(ROOT / "data" / "skills_v24" / f"{name}.jsonl"):
            prompt = normalize(row.get("messages", [{}])[0].get("content", ""))
            if prompt in holdout_prompts:
                leaked.append(name)
                break
    if leaked:
        reasons.append("holdout_leakage:" + ",".join(sorted(set(leaked))))

    payload = {
        "recipe": "v24 teacher traces + curriculum + deterministic routing",
        "baseline": {"arith": base_arith, "date": base_date},
        "arithmetic_adapter": {"arith": a_arith, "date": a_date},
        "ab_adapter": {"arith": ab_arith, "date": ab_date,
                       "arith_forgetting": ab_arith - a_arith},
        "extraction": {
            "a_arith": a["arith"].get("extraction_rate"),
            "a_date": a["date"].get("extraction_rate"),
            "ab_arith": ab["arith"].get("extraction_rate"),
            "ab_date": ab["date"].get("extraction_rate"),
        },
        "pipeline": {"passed": pipe.get("passed"),
                     "total": pipe.get("total"),
                     "guards": guards,
                     "filter_ok": pipeline.get("filter", {}).get("filter_ok")},
        "chat": {"passed": chat.get("passed"), "total": chat.get("total")},
        "router": {"passed": router["passed"], "total": router["total"]},
        "holdout50": {"rows": len(holdout_prompts),
                      "max_jaccard": audit.get("max_jaccard"),
                      "nearest": audit.get("nearest"),
                      "failures": len(audit.get("failures", [])),
                      "leaked_mixes": sorted(set(leaked))},
        "reasons": reasons,
        "all_passed": not reasons,
        "verdict": ("skill acquisition gate passed" if not reasons
                    else "rejected or incomplete"),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if not reasons else 1


if __name__ == "__main__":
    raise SystemExit(main())
