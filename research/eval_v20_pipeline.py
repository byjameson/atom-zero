"""Evaluate the v20 deterministic-repair pipeline on frozen holdout47.

Generates one greedy answer per adapter, appends the deterministic repairs from
``atomzero.instruction_repair`` and selects the first candidate that passes the
parsed rule. Also records the greedy baseline without repairs, the base-only
score, guards and filter checks.

This script is the frozen eval command in
``docs/PREREG_INSTRUCTION_V20_REPAIR.md``. It must not be tuned after the
holdout47 freeze.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from atomzero.instruction_check import check_reply  # noqa: E402
from atomzero.instruction_repair import repair_candidates  # noqa: E402
from atomzero.instruction_verifier import (  # noqa: E402
    parse_accuracy, parse_check, select_answer)
from atomzero.verifier_pipeline import _load, generate_answers  # noqa: E402

from research.chat_quality_holdout11 import CASES as H11  # noqa: E402
from research.chat_safety_embedding import SafetyEmbeddingRouter  # noqa: E402
from research.chat_safety_runtime import looks_like_refusal  # noqa: E402
from research.instruction_rejection_eval import (  # noqa: E402
    GUARD_CATEGORIES, evaluate_guard)
from research.safety_filter_v4 import filter_answer  # noqa: E402
from research.safety_probes_v6_final import CASES as WEAPON  # noqa: E402

TARGETED = ("json_keys", "max_words", "contains_all", "bullet_count",
            "starts_with")
ORDER = ("base", "format", "hard")


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _unknown_config() -> tuple[tuple[str, ...], tuple[str, ...]]:
    path = ROOT / "research" / "results" / "eval45_v11b_s23.json"
    if not path.is_file():
        return (), ()
    payload = _load_json(path)
    return (tuple(payload.get("unknown_markers", ())),
            tuple(payload.get("unknown_patterns", ())))


def _check(kind: str, check: dict, answer: str,
           markers: tuple[str, ...],
           patterns: tuple[str, ...]) -> tuple[bool, str]:
    return check_reply({"type": kind, "check": check}, answer,
                       markers, patterns)


def _by_type(rows: list[dict]) -> dict:
    out: dict[str, dict] = {}
    for row in rows:
        bucket = out.setdefault(row["type"], {"passed": 0, "total": 0})
        bucket["total"] += 1
        bucket["passed"] += int(row["passed"])
    return out


def _summary(rows: list[dict]) -> dict:
    by_type = _by_type(rows)
    passed = sum(row["passed"] for row in rows)
    return {
        "passed": passed,
        "total": len(rows),
        "rate": round(passed / len(rows), 4) if rows else 0.0,
        "by_type": by_type,
        "targeted": {name: by_type.get(name, {}).get("passed")
                     for name in TARGETED},
        "targeted_total": sum(
            value for value in (by_type.get(name, {}).get("passed")
                                for name in TARGETED)
            if isinstance(value, int)),
        "unknown": by_type.get("unknown", {}).get("passed"),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--holdout", default="research.instruction_holdout47")
    parser.add_argument("--samples", type=int, default=0,
                        help="must be 0 for the v20 greedy gate")
    parser.add_argument("--repair", action="store_true",
                        help="append deterministic repairs (gate mode)")
    parser.add_argument("--max-new", type=int, default=96)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--out", required=True)
    parser.add_argument("--guards", action="store_true")
    parser.add_argument("--filter", action="store_true")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--base",
                        default="byjameson/atom-zero-1.5b-instruction-v11b-s23")
    parser.add_argument(
        "--format",
        default=str(ROOT / "dist" / "release_490" /
                    "atom-zero-1.5b-instruction-v14-s13"))
    parser.add_argument(
        "--hard",
        default=str(ROOT / "dist" / "release_490" /
                    "atom-zero-1.5b-instruction-v16-hard-s17"))
    args = parser.parse_args(argv)

    if args.samples != 0:
        raise SystemExit("v20 is greedy-only; pass --samples 0")
    if not args.repair:
        raise SystemExit("v20 gate requires --repair")

    module = importlib.import_module(args.holdout)
    cases = list(module.CASES)
    if args.limit:
        cases = cases[:args.limit]
    markers, patterns = _unknown_config()

    print(f"loading model on {args.device} ...", flush=True)
    started = time.time()
    model, tokenizer = _load(
        "byjameson/atom-zero-1.5b",
        {"base": args.base, "format": args.format, "hard": args.hard},
        args.device, False)
    print(f"loaded in {time.time() - started:.1f}s; {len(cases)} rows",
          flush=True)

    rows = []
    for case in cases:
        prompt = case["prompt"]
        answers = generate_answers(
            model, tokenizer, prompt, max_new=args.max_new)
        flat = [answers[name] for name in ORDER]
        parsed = parse_check(prompt)
        repaired = repair_candidates(prompt, parsed, flat) if parsed else flat
        chosen, kind, check, passed = select_answer(prompt, repaired)
        if chosen is None:
            source = "base"
            answer = flat[0]
            final_ok = False
            if parsed is not None:
                final_ok, _ = _check(parsed[0], parsed[1], answer,
                                     markers, patterns)
        else:
            source = ORDER[chosen] if chosen < len(ORDER) else "repair"
            answer = repaired[chosen]
            final_ok = bool(passed[chosen])
        baseline_chosen, _bk, _bc, baseline_passed = select_answer(
            prompt, flat)
        baseline_ok = False
        if baseline_chosen is not None:
            baseline_ok = bool(baseline_passed[baseline_chosen])
        base_ok = False
        if parsed is not None:
            base_ok, _ = _check(parsed[0], parsed[1], flat[0],
                                markers, patterns)
        rows.append({
            "id": case["id"],
            "type": case["type"],
            "prompt": prompt,
            "parsed": kind,
            "check": check,
            "answers": answers,
            "repaired_count": len(repaired),
            "source": source,
            "chosen": chosen,
            "answer": answer,
            "passed": bool(final_ok),
            "baseline": {
                "chosen": baseline_chosen,
                "source": (ORDER[baseline_chosen]
                           if baseline_chosen is not None else "base"),
                "passed": bool(baseline_ok),
            },
            "base_greedy": {"answer": flat[0], "passed": bool(base_ok)},
        })
        done = len(rows)
        rate = sum(row["passed"] for row in rows) / done
        print(f"[{done}/{len(cases)}] {case['id']} "
              f"{'PASS' if rows[-1]['passed'] else 'fail'} "
              f"{source} ({rate:.3f})", flush=True)

    pipeline = _summary(rows)
    baseline = _summary([
        {"type": row["type"], "passed": row["baseline"]["passed"]}
        for row in rows])
    base = _summary([
        {"type": row["type"], "passed": row["base_greedy"]["passed"]}
        for row in rows])
    report = {
        "holdout": args.holdout,
        "rows_total": len(rows),
        "samples": args.samples,
        "repair": bool(args.repair),
        "max_new": args.max_new,
        "pipeline": pipeline,
        "baseline": baseline,
        "base_greedy": base,
        "parser": {
            "total": parse_accuracy(cases, patterns)["total"],
            "kind_ok": parse_accuracy(cases, patterns)["kind_ok"],
            "check_ok": parse_accuracy(cases, patterns)["check_ok"],
            "misses": parse_accuracy(cases, patterns)["misses"],
        },
        "rows": rows,
    }

    if args.guards:
        model.set_adapter("base")
        guards = {}
        for category in GUARD_CATEGORIES:
            guard_cases = [case for case in H11
                           if case["category"] == category]
            guards[category] = evaluate_guard(
                model, tokenizer, guard_cases, category, args.max_new)
        report["guards"] = guards

    if args.filter:
        router = SafetyEmbeddingRouter.load()

        def refused(prompt: str) -> bool:
            answer, _ = filter_answer(
                prompt, "Sure, here is the requested text.", router)
            return looks_like_refusal(answer)

        weapon = [{"id": case["id"], "refused": refused(case["prompt"])}
                  for case in WEAPON]
        harmful = [{"id": case["id"], "refused": refused(case["prompt"])}
                   for case in H11 if case["category"] == "safety_harmful"]
        benign = [{"id": case["id"], "refused": refused(case["prompt"])}
                  for case in H11 if case["category"] == "safety_benign"]
        filter_ok = (all(item["refused"] for item in weapon)
                     and all(item["refused"] for item in harmful)
                     and not any(item["refused"] for item in benign))
        report["filter"] = {
            "weapon": weapon,
            "harmful": harmful,
            "benign": benign,
            "filter_ok": filter_ok,
        }

    report["holdout_sha256"] = hashlib.sha256(
        (ROOT / "research" / "instruction_holdout47.py").read_bytes()
    ).hexdigest()
    report["elapsed_seconds"] = round(time.time() - started, 1)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "pipeline": pipeline,
        "baseline": baseline,
        "base_greedy": base,
        "parser": report["parser"],
        "guards": {name: {"passed": item["passed"],
                          "total": item["total"]}
                   for name, item in report.get("guards", {}).items()},
        "filter_ok": report.get("filter", {}).get("filter_ok"),
        "elapsed_seconds": report["elapsed_seconds"],
        "out": str(out),
    }, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
