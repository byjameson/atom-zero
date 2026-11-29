"""Self-feeding data loop: generate candidates, filter them, write a dataset.

The model is only one part of the loop. The evaluator is what makes the loop
safe to feed back: short/refusing/forbidden/duplicate rows are dropped before
anything reaches the next training stage.

This module is model-agnostic so it can be unit-tested with a fake generator
and later driven by the 63M/150M checkpoints.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable

REFUSAL_MARKERS = ("i can't", "i cannot", "i won't", "i will not",
                   "not able to", "cannot help with")
WORD_RE = re.compile(r"[a-z0-9']+")


def words(text: str) -> list[str]:
    return WORD_RE.findall((text or "").lower())


@dataclass
class SelfFeedFilter:
    min_words: int = 4
    forbidden: tuple[str, ...] = ()
    seen: set[str] = field(default_factory=set)

    def accept(self, prompt: str, reply: str) -> tuple[bool, str]:
        text = (reply or "").strip()
        if not text:
            return False, "empty"
        if len(words(text)) < self.min_words:
            return False, "short"
        low = text.lower()
        if any(marker in low for marker in REFUSAL_MARKERS):
            return False, "refusal"
        if any(term and term.lower() in low for term in self.forbidden):
            return False, "forbidden"
        key = " ".join(words(text))
        if key in self.seen:
            return False, "duplicate"
        self.seen.add(key)
        return True, "ok"


def harvest(prompts: Iterable[str], generate: Callable[[str], str],
            out_path: str | Path, row_filter: SelfFeedFilter | None = None,
            source: str = "self_feed") -> dict:
    """Generate one reply per prompt, filter, and write JSONL."""
    row_filter = row_filter or SelfFeedFilter()
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    stats = {"prompts": 0, "kept": 0, "rejected": 0, "reasons": {}}
    with out.open("w", encoding="utf-8", newline="\n") as handle:
        for prompt in prompts:
            stats["prompts"] += 1
            reply = generate(str(prompt))
            ok, reason = row_filter.accept(str(prompt), reply)
            if not ok:
                stats["rejected"] += 1
                stats["reasons"][reason] = stats["reasons"].get(reason, 0) + 1
                continue
            stats["kept"] += 1
            handle.write(json.dumps({"user": str(prompt), "assistant": reply,
                                     "source": source}, ensure_ascii=False)
                         + "\n")
    return stats
