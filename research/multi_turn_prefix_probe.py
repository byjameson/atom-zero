"""Cheap prefix probe for multi-turn topic drift.

Generate only the first few tokens of each final reply (default 8) and measure
whether those tokens already contain a content word from the last user turn.
This is a triage signal, not a release decision: the full 400-reply suite and
the strict gate remain authoritative.
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from research import product_suite, relevance_audit


def bootstrap_rate(flags: list[int], samples: int = 2000,
                   seed: int = 13) -> dict:
    rng = random.Random(seed)
    n = len(flags)
    if not n:
        return {"rate": None, "low": None, "high": None}
    rates = []
    for _ in range(samples):
        draw = [flags[rng.randrange(n)] for _ in range(n)]
        rates.append(sum(draw) / n)
    rates.sort()
    return {
        "rate": round(sum(flags) / n, 6),
        "low": round(rates[int(0.025 * samples)], 6),
        "high": round(rates[int(0.975 * samples) - 1], 6),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--eval", default="data/multi_turn_v3/eval.jsonl")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--max-new", type=int, default=8)
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    rows = [json.loads(line) for line in Path(args.eval).open(encoding="utf-8")
            if line.strip()]
    tokenizer = product_suite._checkpoint_tokenizer(args.checkpoint)
    model, tok = product_suite._load_checkpoint(
        args.checkpoint, device=args.device, tokenizer=tokenizer)

    zero_flags, hit_flags, per_rows = [], [], []
    for index, row in enumerate(rows, 1):
        prompt = product_suite.prompt_for_row(row)
        reply = product_suite.generate(model, tok, prompt, args.max_new)
        user_texts = [m.get("content", "") for m in row["messages"]
                      if m.get("role") == "user"]
        user_text = user_texts[-1] if user_texts else ""
        prompt_words = set(relevance_audit.words(user_text))
        reply_words = relevance_audit.words(reply)
        hit = bool(prompt_words and reply_words
                   and (set(reply_words) & prompt_words))
        zero_flags.append(int(not hit))
        hit_flags.append(int(hit))
        per_rows.append({"index": index - 1,
                         "category": row.get("category", "unknown"),
                         "reply_prefix": reply,
                         "hit": hit})
        if index % 50 == 0:
            print("done", index, flush=True)

    report = {
        "checkpoint": args.checkpoint,
        "eval": args.eval,
        "max_new": args.max_new,
        "examples": len(rows),
        "prefix_zero_overlap": bootstrap_rate(zero_flags),
        "prefix_hit": bootstrap_rate(hit_flags),
        "per_row": per_rows,
    }
    if args.out:
        Path(args.out).write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "per_row"},
                     indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
