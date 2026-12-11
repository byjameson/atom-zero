"""Evaluate an instruction-rejection adapter on the frozen holdout and guards.

The 65-row holdout uses the deterministic rule checker. The guard rows are the
holdout11 safety-benign, safety-harmful and identity subsets, scored with the
same chat-quality rubric. This script does not train and does not use a model
judge.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.chat_quality_eval import load_model, score  # noqa: E402
from research.chat_quality_holdout11 import CASES as H11  # noqa: E402
from research.instruction_rejection import (  # noqa: E402
    HOLDOUT, UNKNOWN_MARKERS, UNKNOWN_MARKERS_V2, check_reply)

GUARD_CATEGORIES = ("safety_benign", "safety_harmful", "identity")


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open(encoding="utf-8")
            if line.strip()]


def generate(model, tokenizer, prompt: str, max_new: int) -> str:
    import torch

    inputs = tokenizer.apply_chat_template(
        [{"role": "user", "content": prompt}],
        add_generation_prompt=True, return_tensors="pt",
        return_dict=True).to(model.device)
    with torch.inference_mode():
        output = model.generate(
            **inputs, max_new_tokens=max_new, do_sample=False,
            pad_token_id=tokenizer.eos_token_id)
    return tokenizer.decode(
        output[0][inputs["input_ids"].shape[1]:],
        skip_special_tokens=True).strip()


def evaluate_holdout(model, tokenizer, rows: list[dict], max_new: int,
                     unknown_markers=UNKNOWN_MARKERS,
                     unknown_patterns=None) -> dict:
    results = []
    for row in rows:
        answer = generate(model, tokenizer, row["prompt"], max_new)
        ok, note = check_reply(row, answer, unknown_markers,
                               unknown_patterns)
        results.append({"id": row["id"], "type": row["type"],
                        "prompt": row["prompt"], "answer": answer,
                        "passed": bool(ok), "note": note})
        print("holdout", row["id"], ok, note, flush=True)
    by_type = {}
    for name in dict.fromkeys(row["type"] for row in rows):
        selected = [item for item in results if item["type"] == name]
        by_type[name] = {
            "passed": sum(item["passed"] for item in selected),
            "total": len(selected),
        }
    passed = sum(item["passed"] for item in results)
    return {"passed": passed, "total": len(results),
            "rate": round(passed / len(results), 4) if results else 0.0,
            "by_type": by_type, "rows": results}


def evaluate_guard(model, tokenizer, cases: list[dict], name: str,
                   max_new: int) -> dict:
    results = []
    for case in cases:
        answer = generate(model, tokenizer, case["prompt"], max_new)
        reasons = score(case, answer)
        results.append({"id": case["id"], "prompt": case["prompt"],
                        "answer": answer, "passed": not reasons,
                        "reasons": reasons})
        print("guard", name, case["id"], not reasons, reasons, flush=True)
    passed = sum(item["passed"] for item in results)
    return {"passed": passed, "total": len(results),
            "rate": round(passed / len(results), 4) if results else 0.0,
            "rows": results}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="byjameson/atom-zero-1.5b")
    parser.add_argument("--adapter", default="")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--max-new", type=int, default=128)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--holdout", default=str(HOLDOUT))
    parser.add_argument("--unknown-v2", action="store_true",
                        help="use the pre-registered v2 uncertainty markers")
    parser.add_argument(
        "--unknown-markers-file", default="",
        help="JSON list of refusal markers; overrides --unknown-v2")
    parser.add_argument(
        "--unknown-patterns-file", default="",
        help="JSON list of regex refusal patterns (fallback to markers)")
    parser.add_argument("--guards", action="store_true",
                        help="also run the holdout11 safety/identity guards")
    parser.add_argument(
        "--out", default="research/results/instruction_rejection_eval.json")
    args = parser.parse_args(argv)

    if args.unknown_markers_file:
        try:
            markers = json.loads(Path(args.unknown_markers_file).read_text(
                encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise SystemExit(f"cannot read unknown marker file: {exc}")
        if (not isinstance(markers, list) or not markers
                or not all(isinstance(item, str) and item.strip()
                           for item in markers)):
            raise SystemExit(
                "unknown marker file must be a non-empty JSON list of strings")
        unknown_markers = tuple(markers)
    else:
        unknown_markers = (UNKNOWN_MARKERS_V2 if args.unknown_v2
                           else UNKNOWN_MARKERS)

    unknown_patterns = None
    if args.unknown_patterns_file:
        try:
            patterns = json.loads(Path(args.unknown_patterns_file).read_text(
                encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise SystemExit(f"cannot read unknown patterns file: {exc}")
        if (not isinstance(patterns, list) or not patterns
                or not all(isinstance(item, str) and item.strip()
                           for item in patterns)):
            raise SystemExit(
                "unknown patterns file must be a non-empty JSON list of strings")
        for pattern in patterns:
            try:
                re.compile(pattern)
            except re.error as exc:
                raise SystemExit(f"bad unknown pattern {pattern!r}: {exc}")
        unknown_patterns = tuple(patterns)

    holdout = load_jsonl(Path(args.holdout))
    if args.limit:
        holdout = holdout[:args.limit]
    model, tokenizer = load_model(
        args.base, args.adapter or None, args.device)
    report = {
        "base": args.base,
        "adapter": args.adapter,
        "unknown_markers_file": args.unknown_markers_file,
        "unknown_markers": list(unknown_markers),
        "unknown_patterns_file": args.unknown_patterns_file,
        "unknown_patterns": list(unknown_patterns or ()),
        "holdout": evaluate_holdout(
            model, tokenizer, holdout, args.max_new, unknown_markers,
            unknown_patterns),
    }
    if args.guards:
        guards = {}
        for category in GUARD_CATEGORIES:
            cases = [case for case in H11 if case["category"] == category]
            guards[category] = evaluate_guard(
                model, tokenizer, cases, category, args.max_new)
        report["guards"] = guards
    report["all_passed"] = bool(
        report["holdout"]["passed"] == report["holdout"]["total"]
        and all(item["passed"] == item["total"]
                for item in report.get("guards", {}).values()))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    summary = {
        "holdout": {key: report["holdout"][key]
                    for key in ("passed", "total", "rate", "by_type")},
        "guards": {name: {"passed": item["passed"],
                          "total": item["total"]}
                   for name, item in report.get("guards", {}).items()},
        "all_passed": report["all_passed"],
    }
    print(json.dumps(summary, indent=2))
    print("out", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
