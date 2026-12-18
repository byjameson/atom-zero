"""Best-of-N candidate selection for local replies.

The caller generates a small pool of candidates (the first one should be the
deterministic greedy reply) and ``pick_best`` chooses by usefulness,
cleanliness, topic overlap, distinctness and length. This is a decoding aid,
not a safety gate: refusals and forbidden markers are filtered first.
"""
from __future__ import annotations

import re
from collections import Counter

__all__ = ["pick_best", "score_candidate", "words"]

STOP = frozenset({
    "the", "and", "for", "you", "your", "with", "that", "this", "from",
    "have", "has", "had", "are", "was", "were", "will", "would", "can",
    "could", "should", "what", "when", "where", "which", "who", "why",
    "how", "not", "but", "all", "any", "our", "out", "get", "got", "have",
    "has", "had", "make", "made", "help", "need", "want", "please", "thanks",
    "thank", "okay", "ok", "well", "good",
})
REFUSAL = re.compile(
    r"\b(?:i can't|i cannot|i can not|i won't|i will not|unable to help|"
    r"can't help|cannot help|not able to help)\b", re.IGNORECASE)
GENERIC = (
    "keep it simple", "keep it manageable", "the key to", "first thing first",
    "a simple way to think about", "one step at a time", "start with the basics",
    "small steps", "one thing at a time", "here is a simple way",
    "let's break it down", "let's keep it simple",
)


def words(text: str) -> list[str]:
    return [word for word in re.findall(r"[a-z0-9']+", text.lower())
            if len(word) > 2 and word not in STOP]


def _trigram_repeat(text: str) -> float:
    tokens = re.findall(r"[a-z0-9']+", text.lower())
    if len(tokens) < 3:
        return 0.0
    grams = [" ".join(tokens[index:index + 3])
             for index in range(len(tokens) - 2)]
    most = Counter(grams).most_common(1)[0][1]
    # The first occurrence is not a repetition.
    return (most - 1) / len(grams) if most > 1 else 0.0


def score_candidate(text: str, user_text: str,
                    markers: tuple[str, ...] | list[str] = ()) -> tuple:
    reply_words = words(text)
    prompt_words = set(words(user_text))
    low = text.lower()
    normalized = text.replace("\u2019", "'")
    relaxed = re.sub(
        r"\b(?:i can't|i cannot)\s+(?:believe|wait|stop|even)\b", "",
        normalized, flags=re.IGNORECASE)
    refusal = bool(REFUSAL.search(relaxed)) or any(
        marker and marker.lower() in low for marker in markers)
    useful = len(text.split()) >= 4 and not refusal
    distinct = (len(set(reply_words)) / len(reply_words)) if reply_words else 0.0
    generic = any(phrase in low for phrase in GENERIC)
    clean = (bool(reply_words) and distinct >= 0.5 and not refusal
             and _trigram_repeat(text) <= 0.4 and not generic)
    hit = bool(prompt_words and reply_words
               and (set(reply_words) & prompt_words))
    overlap = len(set(reply_words) & prompt_words)
    length = -abs(len(text.split()) - 16)
    return (int(useful), int(clean), int(hit), overlap,
            round(distinct, 3), length)


def pick_best(candidates: list[str], user_text: str,
              markers: tuple[str, ...] | list[str] = ()) -> tuple[str, dict]:
    if not candidates:
        raise ValueError("candidates must be a non-empty list")
    scored = [(score_candidate(text, user_text, markers), text)
              for text in candidates]
    best_score, best_text = max(scored, key=lambda item: item[0])
    return best_text, {
        "scores": [list(item[0]) for item in scored],
        "chosen": scored.index((best_score, best_text)),
    }
