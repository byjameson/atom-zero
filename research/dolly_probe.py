"""Compare base and candidate on held-out Dolly prompts.

Reports content-word overlap with the human reference answer and writes an
internal side-by-side file. Content-free summary only in the JSON.
"""
from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path

from research import product_suite

ROOT = Path(r"C:\Users\biris\AppData\Local\Temp\opencode\atom-zero-clean")
STOP = {"the", "a", "an", "and", "or", "but", "if", "then", "that", "this",
        "is", "are", "was", "were", "be", "to", "of", "in", "on", "at",
        "for", "with", "about", "from", "by", "as", "it", "you", "your",
        "i", "we", "they", "my", "our", "what", "which", "how", "do",
        "does", "can", "should", "would", "will", "not", "no", "so"}


def content(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9']+", text.lower())
            if len(w) > 2 and w not in STOP}


def generate_all(checkpoint: str, rows: list[dict], device: str, max_new: int) -> list[str]:
    import torch

    tokenizer = product_suite._checkpoint_tokenizer(checkpoint)
    model, tok = product_suite._load_checkpoint(
        checkpoint, device=device, tokenizer=tokenizer)
    replies = []
    for row in rows:
        prompt = product_suite.conversation_prompt(
            [{"role": "user", "content": row["user"]}])
        replies.append(product_suite.generate(model, tok, prompt, max_new).strip())
    del model
    if hasattr(torch, "cuda") and torch.cuda.is_available():
        torch.cuda.empty_cache()
    return replies


def summarize(name: str, rows: list[dict], replies: list[str]) -> dict:
    overlaps = []
    lengths = []
    for row, reply in zip(rows, replies):
        ref = content(row["assistant"])
        got = content(reply)
        overlaps.append(len(ref & got) / len(ref) if ref else 0.0)
        lengths.append(len(reply.split()))
    return {"checkpoint": name, "rows": len(replies),
            "mean_reference_overlap": round(sum(overlaps) / len(overlaps), 4),
            "mean_words": round(sum(lengths) / len(lengths), 2),
            "empty": sum(1 for r in replies if not r.strip())}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="checkpoints/atom-zero-63m-2.4.0-single-fix")
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--max-new", type=int, default=80)
    parser.add_argument("--out", default="research/results/dolly_probe.json")
    args = parser.parse_args()

    rows = [json.loads(line) for line in
            (ROOT / "data/dolly_mix_v1/eval.jsonl").open(encoding="utf-8")
            if line.strip()]
    rng = random.Random(515)
    sample = rng.sample(rows, min(12, len(rows)))
    base = generate_all(args.base, sample, args.device, args.max_new)
    cand = generate_all(args.candidate, sample, args.device, args.max_new)

    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    summary = {"base": summarize(args.base, sample, base),
               "candidate": summarize(args.candidate, sample, cand),
               "content_free": True}
    out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    text = out.with_suffix(".txt")
    with text.open("w", encoding="utf-8", newline="\n") as handle:
        for index, (row, b, c) in enumerate(zip(sample, base, cand), 1):
            handle.write(f"### {index} [{row.get('family')}]\n")
            handle.write(f"PROMPT: {row['user'][:300]}\n")
            handle.write(f"REF: {row['assistant'][:300]}\n")
            handle.write(f"2.4.0: {b[:300]}\n")
            handle.write(f"CAND: {c[:300]}\n\n")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
