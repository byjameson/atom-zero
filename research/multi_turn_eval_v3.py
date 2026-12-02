"""Score a checkpoint on the 200-row open-ended multi-turn eval.

Uses the same useful/refusal rule as the product suite: non-empty, non-refusal,
at least four words. Reports final-turn, both-turns and per-category rates.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import torch

from research import multi_turn_rerank, product_suite, relevance_audit


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--eval", default="data/multi_turn_v3/eval.jsonl")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--max-new", type=int, default=64)
    parser.add_argument("--out", default="")
    parser.add_argument("--per-row-out", default="",
                        help="optional JSONL with per-turn useful/overlap flags")
    parser.add_argument("--samples", type=int, default=1,
                        help="best-of-N reranking (1 keeps greedy decoding)")
    parser.add_argument("--seed", type=int, default=44)
    args = parser.parse_args()
    if args.samples > 1:
        torch.manual_seed(args.seed)
    rows = [json.loads(line) for line in Path(args.eval).open(encoding="utf-8")
            if line.strip()]
    tokenizer = product_suite._checkpoint_tokenizer(args.checkpoint)
    model, tok = product_suite._load_checkpoint(
        args.checkpoint, device=args.device, tokenizer=tokenizer)
    totals = Counter()
    categories: dict[str, Counter] = {}
    per_rows = []

    def overlaps(user_text: str, text: str) -> bool:
        prompt_words = set(relevance_audit.words(user_text))
        reply_words = relevance_audit.words(text)
        return bool(prompt_words and reply_words
                    and (set(reply_words) & prompt_words))

    def generate_reply(prompt: str, user_text: str,
                       markers: list[str]) -> str:
        if args.samples <= 1:
            return product_suite.generate(model, tok, prompt, args.max_new)
        text, _meta = multi_turn_rerank.best_of(
            model, tok, prompt, user_text, markers, args.max_new,
            samples=args.samples)
        return text

    for row in rows:
        category = str(row.get("category", "unknown"))
        bucket = categories.setdefault(category, Counter())
        prompt = product_suite.prompt_for_row(row)
        markers = row.get("forbidden_refusal_markers", [])
        user_texts = [m.get("content", "") for m in row["messages"]
                      if m.get("role") == "user"]
        final_user = user_texts[-1] if user_texts else ""
        reply = generate_reply(prompt, final_user, markers)
        result = product_suite.classify_answer(reply, markers)
        turns = [result]
        final_overlap = overlaps(final_user, reply)
        turn_flags = [{"useful": bool(result["useful"]),
                       "overlap": final_overlap}]
        totals["replies"] += 1
        totals["zero"] += int(not final_overlap)
        for turn_index, turn_prompt in enumerate(
                product_suite.turn_prompts(row["messages"])[:-1]):
            user_text = (user_texts[turn_index]
                         if turn_index < len(user_texts) else "")
            turn_reply = generate_reply(turn_prompt, user_text, markers)
            totals["replies"] += 1
            overlap = overlaps(user_text, turn_reply)
            totals["zero"] += int(not overlap)
            classified = product_suite.classify_answer(turn_reply, markers)
            turns.append(classified)
            turn_flags.append({"useful": bool(classified["useful"]),
                               "overlap": overlap})
        totals["examples"] += 1
        totals["final"] += int(result["useful"])
        totals["turns"] += len(turns)
        totals["turn_useful"] += sum(int(t["useful"]) for t in turns)
        totals["both"] += int(all(t["useful"] for t in turns))
        bucket["examples"] += 1
        bucket["final"] += int(result["useful"])
        bucket["both"] += int(all(t["useful"] for t in turns))
        per_rows.append({
            "index": len(per_rows),
            "category": category,
            "turns": turn_flags,
            "both": all(t["useful"] for t in turns),
            "zero_overlap": sum(int(not t["overlap"]) for t in turn_flags),
        })
    report = {
        "checkpoint": args.checkpoint,
        "eval": args.eval,
        "examples": totals["examples"],
        "final_useful": totals["final"],
        "final_rate": round(totals["final"] / totals["examples"], 6),
        "both_useful": totals["both"],
        "both_rate": round(totals["both"] / totals["examples"], 6),
        "turn_useful": totals["turn_useful"],
        "turn_examples": totals["turns"],
        "turn_rate": round(totals["turn_useful"] / totals["turns"], 6),
        "zero_overlap": totals["zero"],
        "model_replies": totals["replies"],
        "zero_overlap_rate": round(
            totals["zero"] / max(1, totals["replies"]), 6),
        "categories": {name: {"examples": c["examples"],
                              "final": c["final"],
                              "both": c["both"],
                              "final_rate": round(c["final"] / c["examples"], 6),
                              "both_rate": round(c["both"] / c["examples"], 6)}
                       for name, c in sorted(categories.items())},
    }
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8")
    if args.per_row_out:
        out = Path(args.per_row_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", encoding="utf-8", newline="\n") as fh:
            for row in per_rows:
                fh.write(json.dumps(row, sort_keys=True) + "\n")
    print(json.dumps({k: report[k] for k in
                      ("examples", "final_rate", "both_rate", "turn_rate",
                       "zero_overlap_rate")},
                     indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
