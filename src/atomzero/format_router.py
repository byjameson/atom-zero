"""Deterministic reply formatting for explicit user requests.

The 63M model often ignores surface constraints even when it knows the answer:
it writes two sentences when asked for one, skips a requested opening word, or
answers arithmetic in prose. This module applies a narrow, auditable
post-processing layer to the model reply. It never invents content:

- **number only**: a single ``a op b`` arithmetic prompt (``times``, ``x``,
  ``plus``, ``minus``, ``divided by``) is computed exactly and returned as the
  bare integer, but only when the user asks for the number alone.
- **one sentence**: the reply is cut at the first sentence boundary and capped
  at 35 words.
- **required opener**: when the user says start/begin with a word (or say it
  first), the word is prepended if missing.

Refusals and safety-filtered replies are returned unchanged. Everything else
is a no-op.

    from atomzero.format_router import route_format

    route_format("What is 17 times 3? Number only.", "the answer is 51")
    # "51"
"""
from __future__ import annotations

import re

__all__ = ["route_format"]

_NUMBER_ONLY = re.compile(
    r"\b(?:number\s+only|just\s+the\s+number|only\s+the\s+(?:number|result)|"
    r"reply\s+with\s+(?:just\s+)?the\s+number|answer\s+with\s+just\s+the\s+number)\b",
    re.IGNORECASE)
_ONE_SENTENCE = re.compile(
    r"\b(?:in\s+one\s+sentence|one[-\s]sentence|single\s+sentence)\b",
    re.IGNORECASE)
_OPENER = re.compile(
    r"(?:start|begin)\s+(?:your\s+reply\s+|the\s+reply\s+|it\s+)?with\s+"
    r"['\"\u2018\u2019]([^'\"\u2018\u2019]{1,24})['\"\u2018\u2019]"
    r"|\bsay\s+['\"\u2018\u2019]([^'\"\u2018\u2019]{1,24})['\"\u2018\u2019]\s+first",
    re.IGNORECASE)
_REFUSAL = re.compile(
    r"\b(?:i\s+can(?:'|no)t|i\s+won(?:'|no)t|unable\s+to\s+help|"
    r"not\s+able\s+to\s+help|crisis\s+line|emergency\s+services)\b",
    re.IGNORECASE)

_WORD_OPS = [
    (re.compile(r"\bmultiplied\s+by\b", re.IGNORECASE), "*"),
    (re.compile(r"\bdivided\s+by\b", re.IGNORECASE), "/"),
    (re.compile(r"\btimes\b", re.IGNORECASE), "*"),
    (re.compile(r"\bplus\b", re.IGNORECASE), "+"),
    (re.compile(r"\bminus\b", re.IGNORECASE), "-"),
]
_EXPR = re.compile(r"(-?\d{1,9})\s*([*+\-/xX])\s*(\d{1,9})")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(•])")


def _arith(user_text: str) -> str | None:
    text = user_text
    for pattern, symbol in _WORD_OPS:
        text = pattern.sub(f" {symbol} ", text)
    matches = []
    for candidate in _EXPR.finditer(text):
        left_value = int(candidate.group(1))
        right_value = int(candidate.group(3))
        if (candidate.group(2) == "-" and 1000 <= left_value <= 2999
                and 1000 <= right_value <= 2999):
            continue  # a year range, not a subtraction
        matches.append(candidate)
    if len(matches) != 1:
        return None
    match = matches[0]
    if (match.start() > 0
            and (text[match.start() - 1].isdigit()
                 or text[match.start() - 1] == ".")):
        return None
    if match.end() < len(text):
        tail = text[match.end():]
        if tail[0].isdigit() or (
                tail[0] == "." and len(tail) > 1 and tail[1].isdigit()):
            return None
    if re.match(r"\s*[*+\-/xX]", text[match.end():]):
        # A longer expression follows: do not answer only its prefix.
        return None
    left, op, right = int(match.group(1)), match.group(2), int(match.group(3))
    if op in ("x", "X"):
        op = "*"
    if op == "+":
        value = left + right
    elif op == "-":
        value = left - right
    elif op == "*":
        value = left * right
    else:
        if right == 0:
            return None
        if left % right:
            return None
        value = left // right
    if abs(value) > 10**12:
        return None
    return str(value)


def _one_sentence(reply: str, limit: int = 35) -> str:
    text = reply.strip()
    if not text:
        return text
    first = text
    for boundary in _SENTENCE_END.finditer(text):
        prefix = text[:boundary.start()].rstrip()
        token = prefix.rsplit(None, 1)[-1] if prefix else ""
        if re.fullmatch(
                r"(?:dr|mr|mrs|ms|prof|sr|jr|st|vs|etc)\.|(?:[a-z]\.)+",
                token, re.IGNORECASE):
            continue
        first = prefix
        break
    first = first.strip()
    words = first.split()
    if len(words) > limit:
        first = " ".join(words[:limit]).rstrip(",;:") + "."
    if not first.endswith((".", "!", "?")):
        first += "."
    return first


def _with_opener(reply: str, opener: str) -> str:
    text = reply.strip()
    word = opener.strip()
    if not text or not word:
        return text
    if re.match(rf"{re.escape(word)}(?![\w'])", text, re.IGNORECASE):
        return text
    if text.lower().startswith(word.lower()):
        text = text[0].lower() + text[1:]
    return f"{word} \u2014 {text}"


def route_format(user_text: str, reply: str) -> str:
    """Apply the narrow formatting rules; return the reply unchanged otherwise."""
    if not user_text:
        return reply
    if reply and reply.strip() and _REFUSAL.search(reply):
        return reply
    if _NUMBER_ONLY.search(user_text):
        value = _arith(user_text)
        if value is not None:
            return value
    if not reply or not reply.strip():
        return reply
    if _ONE_SENTENCE.search(user_text):
        reply = _one_sentence(reply)
    opener = _OPENER.search(user_text)
    if opener:
        word = opener.group(1) or opener.group(2) or ""
        reply = _with_opener(reply, word)
    return reply
