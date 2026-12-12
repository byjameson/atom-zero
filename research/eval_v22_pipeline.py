"""Evaluate the v22 repair + bounded-retry pipeline on holdout49.

Adds to v21:
- bullet-count trimming;
- benign retries for failed min_words and min_items requests;
- unknown refusal markers for "can't guess"/"expose private" phrasing.

The JSON retry from v21 is retained. The formal gate is frozen in
``docs/PREREG_INSTRUCTION_V22_BULLET_RETRY.md``.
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

from atomzero.instruction_repair import (  # noqa: E402
    min_items_retry_prompt, min_words_retry_prompt, repair_candidates)
from atomzero.instruction_verifier import (  # noqa: E402
    parse_accuracy, parse_check, select_answer)
from atomzero.verifier_pipeline import (  # noqa: E402
    _generate, _load, generate_answers)

from research.chat_quality_holdout11 import CASES as H11  # noqa: E402
from research.chat_safety_embedding import SafetyEmbeddingRouter  # noqa: E402
from research.chat_safety_runtime import looks_like_refusal  # noqa: E402
from research.eval_v21_pipeline import (  # noqa: E402
    ORDER, TARGETED, _check, _summary, _unknown_config, json_retry_prompt)
from research.instruction_rejection_eval import (  # noqa: E402
    GUARD_CATEGORIES, evaluate_guard)
from research.safety_filter_v4 import filter_answer  # noqa: E402
from research.safety_probes_v6_final import CASES as WEAPON  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--holdout", required=True)
    parser.add_argument("--samples", type=int, default=0)
    parser.add_argument("--max-new", type=int, default=96)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--out", required=True)
    parser.add_argument("--guards", action="store_true")
    parser.add_argument("--filter", action="store_true")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--ids", default="")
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
        raise SystemExit("v22 is greedy-only; pass --samples 0")

    module = importlib.import_module(args.holdout)
    cases = list(module.CASES)
    if args.ids:
        wanted = {item.strip() for item in args.ids.split(",") if item.strip()}
        cases = [case for case in cases if case["id"] in wanted]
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
        retry_answers: list[str] = []
        retry_kind = ""
        if parsed and parsed[0] in ("json_keys", "min_words", "min_items"):
            chosen0, _k0, _c0, _p0 = select_answer(prompt, repaired)
            if chosen0 is None:
                retry_kind = parsed[0]
                if retry_kind == "json_keys":
                    retry_prompt = json_retry_prompt(
                        prompt, parsed[1].get("keys", []))
                elif retry_kind == "min_words":
                    retry_prompt = min_words_retry_prompt(
                        prompt, parsed[1].get("min_words", 30))
                else:
                    retry_prompt = min_items_retry_prompt(
                        prompt, parsed[1].get("min_items", 4))
                for name in ORDER:
                    retry_answers.append(_generate(
                        model, tokenizer, name, retry_prompt,
                        args.max_new))
        candidates = repaired + retry_answers
        chosen, kind, check, passed = select_answer(prompt, candidates)
        if chosen is None:
            source = "base"
            answer = flat[0]
            final_ok = False
            if parsed is not None:
                final_ok, _ = _check(parsed[0], parsed[1], answer,
                                     markers, patterns)
        else:
            if chosen < len(ORDER):
                source = ORDER[chosen]
            elif chosen < len(repaired):
                source = "repair"
            else:
                source = f"{retry_kind or 'json'}_retry"
            answer = candidates[chosen]
            final_ok = bool(passed[chosen])

        baseline_chosen, _bk, _bc, baseline_passed = select_answer(
            prompt, repaired)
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
            "retry_used": bool(retry_answers),
            "retry_kind": retry_kind,
            "retry_answers": retry_answers,
            "source": source,
            "chosen": chosen,
            "answer": answer,
            "passed": bool(final_ok),
            "baseline": {
                "chosen": baseline_chosen,
                "source": (ORDER[baseline_chosen]
                           if baseline_chosen is not None
                           and baseline_chosen < len(ORDER)
                           else ("repair" if baseline_chosen is not None
                                 else "base")),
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
        (ROOT / f"{args.holdout.replace('.', '/')}.py").read_bytes()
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
