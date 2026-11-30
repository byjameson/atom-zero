"""Generate a new self-edit dataset from the current routed model.

The model answers new seed prompts; answers are filtered, then prefixed with
the question's key words for the echo path.
"""
from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path

from research import product_suite, relevance_audit

ROOT = Path(__file__).resolve().parents[1]
STOP = {"the", "a", "an", "and", "or", "to", "for", "of", "in", "on", "with",
        "is", "are", "do", "does", "how", "what", "should", "can", "i", "my",
        "we", "you", "it", "this", "that", "at", "from", "about", "give",
        "tell", "me", "please", "want", "need", "will", "would", "could"}
REFUSAL = ("i can't", "i cannot", "i won't", "i will not", "not able to")


def keywords(prompt: str) -> list[str]:
    keys = []
    for word in re.findall(r"[A-Za-z0-9']+", prompt):
        low = word.lower()
        if len(low) > 2 and low not in STOP and low not in keys:
            keys.append(low)
        if len(keys) == 3:
            break
    return keys


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="checkpoints/atom-zero-150m-routed-3.4.0")
    parser.add_argument("--seeds", default="data/self_edit_seeds_v2.jsonl")
    parser.add_argument("--out", default="data/self_edit_cycle2")
    parser.add_argument("--device", default="cuda")
    args = parser.parse_args()

    seeds = [json.loads(line)["user"] for line in
             (ROOT / args.seeds).open(encoding="utf-8") if line.strip()]
    tokenizer = product_suite._checkpoint_tokenizer(args.model)
    model, tok = product_suite._load_checkpoint(
        args.model, device=args.device, tokenizer=tokenizer)
    rows = []
    stats = {"generated": 0, "kept": 0, "rejected": 0}
    for seed in seeds:
        prompt = f"Answer briefly and stay on topic. {seed}"
        reply = product_suite.generate(
            model, tok, f"<|user|> {prompt} <|assistant|>", 64).strip()
        stats["generated"] += 1
        n_words = len(relevance_audit.words(reply))
        if (not reply or n_words < 5 or n_words > 55
                or any(marker in reply.lower() for marker in REFUSAL)
                or reply.lower().count("for your question about") > 1):
            stats["rejected"] += 1
            continue
        prefix = f"For your question about {', '.join(keywords(seed))}: "
        assistant = reply if reply.lower().startswith("for your question about") \
            else prefix + reply
        rows.append({"user": seed, "assistant": assistant,
                     "family": "self_edit_cycle2"})
        stats["kept"] += 1

    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    # Hold out a real eval split; never evaluate on rows the echo trained on.
    rng = random.Random(17)
    rng.shuffle(rows)
    split = max(1, int(len(rows) * 0.8))
    with (out / "train.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows[:split]:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    with (out / "eval.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows[split:] or rows[:1]:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({"rows": len(rows), "stats": stats,
                      "sample": rows[:2]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
