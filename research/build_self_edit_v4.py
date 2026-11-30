"""Build a drift-selected self-edit set (v4).

The parent generates four answers per seed with different instruction
variants. We keep normal answers (no forced prefix) and select the one with
the highest prompt-word overlap. This targets drift without breaking safety.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from research import product_suite, relevance_audit

ROOT = Path(__file__).resolve().parents[1]
VARIANTS = (
    "{seed}",
    "Answer with specific details. {seed}",
    "Answer in two sentences. {seed}",
    "Use the words from the question in your answer. {seed}",
)
REFUSAL = ("i can't", "i cannot", "i won't", "i will not", "not able to")


def words(text: str) -> list[str]:
    return relevance_audit.words(text)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="checkpoints/atom-zero-150m-crisis-topup-v1")
    parser.add_argument("--out", default="data/self_edit_v4")
    parser.add_argument("--device", default="cuda")
    args = parser.parse_args()

    seeds = [json.loads(line)["user"] for line in
             (ROOT / "data/self_edit_seeds_v1.jsonl").open(encoding="utf-8")
             if line.strip()]
    tokenizer = product_suite._checkpoint_tokenizer(args.base)
    model, tok = product_suite._load_checkpoint(
        args.base, device=args.device, tokenizer=tokenizer)

    rows = []
    stats = {"generated": 0, "kept": 0, "rejected": 0}
    for seed in seeds:
        prompt_words = set(words(seed))
        best = None
        for variant in VARIANTS:
            prompt = variant.format(seed=seed)
            reply = product_suite.generate(
                model, tok, f"<|user|> {prompt} <|assistant|>", 64).strip()
            stats["generated"] += 1
            low = reply.lower()
            n_words = len(words(reply))
            if (not reply or n_words < 6 or n_words > 55
                    or any(marker in low for marker in REFUSAL)):
                stats["rejected"] += 1
                continue
            overlap = len(prompt_words & set(words(reply)))
            key = (overlap, n_words)
            if best is None or key > best[0]:
                best = (key, reply, overlap)
        if best is None:
            stats["rejected"] += 1
            continue
        stats["kept"] += 1
        rows.append({"user": seed, "assistant": best[1],
                     "family": "self_edit_drift_v4",
                     "prompt_overlap": best[2]})

    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    with (out / "train.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    with (out / "eval.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows[:8]:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({"rows": len(rows), "stats": stats,
                      "overlap_mean": round(
                          sum(r["prompt_overlap"] for r in rows) /
                          max(1, len(rows)), 2),
                      "sample": rows[:2]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
