"""Measure topic-overlap on the dataset's own reference replies.

The 200-row multi-turn set contains a reference assistant turn for the first
user turn. Comparing those references with the prompt gives a baseline for the
zero-overlap screen used by hf_gate.

Usage: python research/multi_reference_overlap.py
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from research import relevance_audit

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    rows = [json.loads(line) for line in
            (ROOT / "data/multi_turn_v3/eval.jsonl").open(encoding="utf-8")
            if line.strip()]
    zero = 0
    total = 0
    by_category = Counter()
    for row in rows:
        messages = row["messages"]
        for index, message in enumerate(messages):
            if message.get("role") != "user":
                continue
            following = messages[index + 1] if index + 1 < len(messages) else {}
            reference = (following.get("content", "")
                         if following.get("role") == "assistant" else "")
            prompt_words = set(relevance_audit.words(message["content"]))
            reply_words = relevance_audit.words(reference)
            total += 1
            if prompt_words and reply_words and not (
                    set(reply_words) & prompt_words):
                zero += 1
                by_category[row.get("category", "")] += 1
    print(json.dumps({
        "reference_zero_overlap": round(zero / max(1, total), 4),
        "zero": zero,
        "turns": total,
        "by_category": dict(by_category),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
