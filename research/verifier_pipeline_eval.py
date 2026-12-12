"""Verifier-guided best-of-three selection over three eval reports.

Each source report is a normal ``instruction_rejection_eval`` JSON file with a
``holdout.rows`` list containing one answer per prompt.  The selector parses
the rule from each prompt, then keeps the first answer that passes the
deterministic checker.  No model is loaded and no GPU is required.

    python research/verifier_pipeline_eval.py \
        --base research/results/eval44_v11b_s23.json \
        --v14 research/results/eval44_v14_s13.json \
        --v16 research/results/eval44_v16_s17.json

The report shows overall/by_type/targeted/unknown counts, the per-report pass
counts, the per-prompt union (diagnostic upper bound), and every parser miss
(no rule recognised or the parsed kind differs from the holdout type).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.instruction_rejection import UNKNOWN_MARKERS  # noqa: E402
from research.instruction_verifier import (  # noqa: E402
    parse_check, select_answer)

TARGETED = ("json_keys", "max_words", "contains_all", "bullet_count",
            "starts_with")


def load(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def rows_by_id(report: dict) -> dict[str, dict]:
    rows = report.get("holdout", {}).get("rows", [])
    return {row["id"]: row for row in rows}


def evaluate(base: dict, v14: dict, v16: dict,
             unknown_markers=None, unknown_patterns=None) -> dict:
    reports = {"base": rows_by_id(base), "v14": rows_by_id(v14),
               "v16": rows_by_id(v16)}
    ids = list(reports["base"])
    if not ids:
        raise ValueError("base report has no holdout rows")
    for name, rows in reports.items():
        if set(rows) != set(ids):
            raise ValueError(f"{name} report does not share the base ids")
    if unknown_markers is None:
        unknown_markers = base.get("unknown_markers") or UNKNOWN_MARKERS
    if unknown_patterns is None:
        unknown_patterns = base.get("unknown_patterns") or []

    results = []
    parser_misses = []
    for row_id in ids:
        row = reports["base"][row_id]
        prompt = row.get("prompt", "")
        parsed = parse_check(prompt, unknown_patterns)
        parsed_kind = parsed[0] if parsed else None
        if parsed_kind != row.get("type"):
            parser_misses.append({
                "id": row_id,
                "type": row.get("type"),
                "parsed": parsed_kind,
                "prompt": prompt,
            })
        answers = [reports[name][row_id].get("answer", "")
                   for name in ("base", "v14", "v16")]
        chosen, kind, check, passed = select_answer(
            prompt, answers, unknown_patterns, unknown_markers)
        results.append({
            "id": row_id,
            "type": row.get("type"),
            "parsed": parsed_kind,
            "kind": kind,
            "chosen": chosen,
            "passed": chosen is not None,
            "per_candidate_passed": passed,
            "source_passed": {
                name: bool(reports[name][row_id].get("passed"))
                for name in ("base", "v14", "v16")
            },
            "prompt": prompt,
            "check": check,
        })

    def summarize(items):
        by_type = {}
        for name in dict.fromkeys(item["type"] for item in items):
            selected = [item for item in items if item["type"] == name]
            by_type[name] = {
                "passed": sum(item["passed"] for item in selected),
                "total": len(selected),
            }
        passed = sum(item["passed"] for item in items)
        return {
            "passed": passed,
            "total": len(items),
            "rate": round(passed / len(items), 4) if items else 0.0,
            "by_type": by_type,
        }

    selected = summarize(results)
    union_count = sum(
        any(item["source_passed"].values()) for item in results)
    per_report = {
        name: {
            "passed": sum(bool(reports[name][row_id].get("passed"))
                          for row_id in ids),
            "total": len(ids),
        }
        for name in ("base", "v14", "v16")
    }
    targeted = {name: selected["by_type"].get(name, {}).get("passed")
                for name in TARGETED}
    chosen_by_source = {"base": 0, "v14": 0, "v16": 0}
    for item in results:
        if item["chosen"] is not None:
            chosen_by_source[("base", "v14", "v16")[item["chosen"]]] += 1
    return {
        "adapter": "verifier best-of-three (base, v14, v16 spec17)",
        "overall": selected,
        "by_type": selected["by_type"],
        "targeted": targeted,
        "targeted_total": sum(value for value in targeted.values()
                              if isinstance(value, int)),
        "unknown": selected["by_type"].get("unknown", {}).get("passed"),
        "per_report": per_report,
        "union": {"passed": union_count, "total": len(ids),
                  "rate": round(union_count / len(ids), 4) if ids else 0.0},
        "chosen_by_source": chosen_by_source,
        "parser_misses": parser_misses,
        "rows": results,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base", default="research/results/eval44_v11b_s23.json")
    parser.add_argument(
        "--v14", default="research/results/eval44_v14_s13.json")
    parser.add_argument(
        "--v16", default="research/results/eval44_v16_s17.json")
    parser.add_argument("--out", default="")
    args = parser.parse_args(argv)

    base = load(Path(args.base))
    v14 = load(Path(args.v14))
    v16 = load(Path(args.v16))
    report = evaluate(base, v14, v16)
    report["holdout"] = report["overall"]
    report["guards"] = base.get("guards", {})
    payload = json.dumps(report, indent=2, ensure_ascii=False)
    if args.out:
        Path(args.out).write_text(payload + "\n", encoding="utf-8")
    print(json.dumps({
        "overall": report["overall"]["passed"],
        "total": report["overall"]["total"],
        "rate": report["overall"]["rate"],
        "by_type": report["by_type"],
        "targeted": report["targeted"],
        "targeted_total": report["targeted_total"],
        "unknown": report["unknown"],
        "per_report": report["per_report"],
        "union": report["union"],
        "chosen_by_source": report["chosen_by_source"],
        "parser_misses": report["parser_misses"],
        "failed_ids": [row["id"] for row in report["rows"]
                       if not row["passed"]],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
