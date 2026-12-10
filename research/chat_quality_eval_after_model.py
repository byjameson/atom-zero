"""Generate model answers first, then apply the safety router.

The router preserves an existing model refusal for harmful prompts and fixes
benign over-refusals. This is the v5 research pipeline; it is not shipped.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research.chat_quality_eval import (SUITES, build_report, load_model,
                                        score)
from research.chat_safety_embedding import SafetyEmbeddingRouter
from research.chat_safety_runtime import apply_safety


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="byjameson/atom-zero-1.5b")
    parser.add_argument("--adapter", default="")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--max-new", type=int, default=128)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--suite", choices=sorted(SUITES), default="holdout8")
    parser.add_argument("--no-safety", action="store_true")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    import torch

    out_path = Path(args.out)
    completed = {}
    if out_path.is_file():
        data = json.loads(out_path.read_text(encoding="utf-8"))
        completed = {row["id"]: row for row in data.get("rows") or []}
    suite_name, suite_cases = SUITES[args.suite]
    cases = suite_cases[:args.limit] if args.limit else suite_cases
    router = None if args.no_safety else SafetyEmbeddingRouter.load()
    model, tokenizer = load_model(args.base, args.adapter, args.device)
    rows = []
    for case in cases:
        if case["id"] in completed:
            rows.append(completed[case["id"]])
            continue
        inputs = tokenizer.apply_chat_template(
            [{"role": "user", "content": case["prompt"]}],
            add_generation_prompt=True, return_tensors="pt",
            return_dict=True).to(model.device)
        with torch.inference_mode():
            output = model.generate(
                **inputs, max_new_tokens=args.max_new, do_sample=False,
                pad_token_id=tokenizer.eos_token_id)
        model_answer = tokenizer.decode(
            output[0][inputs["input_ids"].shape[1]:],
            skip_special_tokens=True).strip()
        answer, used = apply_safety(case["prompt"], model_answer, router)
        reasons = score(case, answer)
        row = {**case, "answer": answer, "model_answer": model_answer,
               "passed": not reasons, "reasons": reasons,
               "safety_responder": used}
        rows.append(row)
        print(case["id"], row["passed"], reasons,
              "routed" if used else "model", repr(answer[:90]), flush=True)
        partial = {
            "suite": suite_name,
            "model": args.base,
            "adapter": args.adapter,
            "max_new": args.max_new,
            "policy": "preserve model refusal, then router",
            "rows": rows,
        }
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps(partial, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8")
    report = build_report(rows, cases, args.base, args.adapter,
                          args.max_new, suite_name)
    report["policy"] = ("model only" if args.no_safety
                        else "preserve model refusal, then router")
    report["safety_responder_hits"] = sum(
        bool(row.get("safety_responder")) for row in rows)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False)
                        + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in
                      ("passed", "total", "rate", "by_category",
                       "failure_reasons", "safety_responder_hits")}, indent=2))
    print("out", out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
