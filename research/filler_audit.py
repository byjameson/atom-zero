"""Filler / specificity audit for multi-turn diagnostic text files.

Catches the failure mode that rejected coherence v1: replies that are
grammatical and long enough for the word-count metric but carry no content
from the user turn ("Yes, the key to a simple way to think about it.").

A reply counts as filler when any of these holds:
- it shares no content word with the last user turn
- fewer than half of its content words are distinct
- one trigram covers more than 40% of its trigrams
- it uses a generic template phrase and shares no prompt content word
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from research import relevance_audit

GENERIC = [
    "keep it simple", "keep it manageable", "the key to", "first thing first",
    "a simple way to think about", "one step at a time", "start with the basics",
    "keep the first thing", "small steps", "one thing at a time",
    "here is a simple way", "let's break it down", "let's keep it simple",
]


def trigram_repetition(text: str) -> float:
    words = re.findall(r"[a-z0-9']+", text.lower())
    if len(words) < 3:
        return 0.0
    grams = [" ".join(words[i:i + 3]) for i in range(len(words) - 2)]
    counts = Counter(grams)
    return counts.most_common(1)[0][1] / len(grams)


def audit_block(block: dict) -> dict:
    prompt = relevance_audit.last_user_turn(block["prompt"])
    reply = block["reply"]
    reply_words = relevance_audit.words(reply)
    prompt_words = set(relevance_audit.words(prompt))
    overlap = sum(1 for w in reply_words if w in prompt_words)
    distinct = len(set(reply_words))
    ratio = distinct / len(reply_words) if reply_words else 0.0
    rep = trigram_repetition(reply)
    low = reply.lower()
    generic_hit = next((g for g in GENERIC if g in low), "")
    refusal = bool(relevance_audit.REFUSAL.search(reply))
    zero_overlap = (bool(reply_words) and overlap == 0 and not refusal)
    filler = (zero_overlap or ratio < 0.5 or rep > 0.4
              or (bool(generic_hit) and overlap == 0))
    return {
        "words": len(reply_words),
        "distinct_ratio": round(ratio, 3),
        "prompt_overlap": overlap,
        "trigram_repeat": round(rep, 3),
        "generic": generic_hit,
        "zero_overlap": zero_overlap,
        "filler": filler,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    blocks = relevance_audit.parse(Path(args.path))
    rows = [audit_block(b) for b in blocks]
    total = len(rows)
    filler = sum(1 for r in rows if r["filler"])
    generic = Counter(r["generic"] for r in rows if r["generic"])
    generic_count = sum(generic.values())
    summary = {
        "replies": total,
        "empty": sum(1 for b in blocks if not b["reply"].strip()),
        "filler": filler,
        "filler_rate": round(filler / total, 4) if total else None,
        "zero_overlap": sum(1 for r in rows if r["zero_overlap"]),
        "low_distinct": sum(1 for r in rows if r["distinct_ratio"] < 0.5),
        "high_trigram_repeat": sum(1 for r in rows if r["trigram_repeat"] > 0.4),
        "generic": generic_count,
        "generic_rate": round(generic_count / total, 4) if total else None,
        "generic_phrases": generic.most_common(6),
        "mean_words": round(sum(r["words"] for r in rows) / total, 2) if total else None,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({Path(args.path).stem: summary}, indent=2) + "\n",
                   encoding="utf-8")
    print(json.dumps({Path(args.path).stem: summary}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
