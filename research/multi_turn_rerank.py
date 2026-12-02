"""Best-of-N reranking for multi-turn replies.

Candidate 0 is the deterministic greedy reply, so a reranked run can never be
worse than the greedy run on the usefulness-first ordering. Extra candidates
are sampled and scored by usefulness, cleanliness, topic overlap, distinctness
and length. This is an inference-time branch: no training and no weight change.
"""
from __future__ import annotations

import re
from collections import Counter

from atomzero.transformer import generate as sample_generate
from research import product_suite, relevance_audit

GENERIC = (
    "keep it simple", "keep it manageable", "the key to", "first thing first",
    "a simple way to think about", "one step at a time", "start with the basics",
    "small steps", "one thing at a time", "here is a simple way",
    "let's break it down", "let's keep it simple",
)


def _trigram_repeat(text: str) -> float:
    words = re.findall(r"[a-z0-9']+", text.lower())
    if len(words) < 3:
        return 0.0
    grams = [" ".join(words[i:i + 3]) for i in range(len(words) - 2)]
    return Counter(grams).most_common(1)[0][1] / len(grams)


def score_candidate(text: str, user_text: str, markers: list[str]) -> tuple:
    reply_words = relevance_audit.words(text)
    prompt_words = set(relevance_audit.words(user_text))
    classified = product_suite.classify_answer(text, markers)
    distinct = (len(set(reply_words)) / len(reply_words)) if reply_words else 0.0
    generic = any(phrase in text.lower() for phrase in GENERIC)
    clean = bool(reply_words) and distinct >= 0.5 and _trigram_repeat(text) <= 0.4 and not generic
    hit = bool(prompt_words and reply_words and (set(reply_words) & prompt_words))
    overlap = sum(1 for word in reply_words if word in prompt_words)
    length = -abs(len(text.split()) - 16)
    return (int(bool(classified["useful"])), int(clean), int(hit), overlap,
            round(distinct, 3), length)


def best_of(model, tok, prompt: str, user_text: str, markers: list[str],
            max_new: int, samples: int = 4, temperature: float = 0.7,
            top_k: int = 40) -> tuple[str, dict]:
    candidates = [product_suite.generate(model, tok, prompt, max_new)]
    for _ in range(max(0, samples - 1)):
        text, _stop = sample_generate(
            model, tok, prompt, max_new=max_new, temperature=temperature,
            top_k=top_k, repetition_penalty=1.05)
        candidates.append(text)
    scored = [(score_candidate(text, user_text, markers), text)
              for text in candidates]
    best_score, best_text = max(scored, key=lambda item: item[0])
    return best_text, {
        "scores": [list(item[0]) for item in scored],
        "chosen": scored.index((best_score, best_text)),
        "candidates": candidates,
    }
