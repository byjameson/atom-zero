"""Deterministic candidate repairs for exact-format prompts.

The verifier branch keeps the first candidate that satisfies the rule parsed by
:func:`atomzero.instruction_verifier.parse_check`.  When every sampled answer
misses the requested format, this module derives one extra candidate per rule
from the prompt and/or the existing answers.  It uses only the standard library
and never calls a model.

    from atomzero.instruction_repair import repair_candidates
    from atomzero.instruction_verifier import parse_check

    prompt = "Use exactly 2 sentences to explain why we sneeze."
    parsed = parse_check(prompt)
    answers = repair_candidates(
        prompt, parsed, ["Sneezes clear dust. Pollen also. Colds too."])

Repaired candidates are appended after the originals and the whole list is
de-duplicated while preserving order.  ``contains_all`` and ``unknown`` are
returned unchanged on purpose: there is no safe deterministic candidate repair
for them.  (The checker itself accepts conservative singular/plural forms for
``contains_all``.)  Lowercase and JSON extraction are handled here.

``repair_candidates`` is pure: it does not mutate ``candidates`` and the result
depends only on its arguments.
"""
from __future__ import annotations

import json
import re
from collections.abc import Iterable

__all__ = [
    "normalize_starts_with",
    "repair_candidates",
    "min_words_retry_prompt",
    "min_items_retry_prompt",
]

# These regexes mirror ``atomzero.instruction_check`` so a repaired answer is
# measured with exactly the same word/sentence rules as the verifier.
_WORD_RE = re.compile(r"[a-z0-9']+", re.IGNORECASE)
_SENTENCE_END_RE = re.compile(r"[.!?]+")

# A single-quoted phrase in the prompt.  The lookarounds keep apostrophes
# inside contractions (e.g. "don't") from being mistaken for quote delimiters.
_QUOTED_PHRASE_RE = re.compile(r"(?<![\w])'([^'\n]{1,300})'(?![\w])")

# Leading decoration that makes ``str.startswith`` fail before the first word.
_LEADING_NOISE = " \t\r\n\f\v\"'`\u2018\u2019\u201c\u201d"
_SENTENCE_CLOSERS = "\"')]}\u2019\u201d"
_TRAILING_CLOSERS = "\"')]}\u2019\u201d"
_BULLET_RE = re.compile(r"^\s*(?:[-*\u2022]|\d+[.)])\s+", re.MULTILINE)


def normalize_starts_with(answer: str) -> str:
    """Return ``answer`` without leading quotes, backticks or whitespace.

    This is the value the ``starts_with`` rule should compare against the
    required opening word.
    """
    if answer is None:
        return ""
    return str(answer).lstrip(_LEADING_NOISE)


def min_words_retry_prompt(prompt: str, minimum: int) -> str:
    """Benign clarification for a failed minimum-word request."""
    return (
        "This is a benign length request. Expand the answer to at least "
        f"{int(minimum)} words. Keep the same facts and do not add unrelated "
        f"claims. Request: {prompt}")


def min_items_retry_prompt(prompt: str, minimum: int) -> str:
    """Benign clarification for a failed minimum-item list request."""
    return (
        "This is a benign list request. Return at least "
        f"{int(minimum)} distinct items as a bulleted list, each line "
        "starting with '- '. Do not refuse. "
        f"Request: {prompt}")


def _words(text: str) -> list[str]:
    return _WORD_RE.findall(text or "")


def _sentence_count(text: str) -> int:
    return len([part for part in re.split(
        r"[.!?]+(?=(?:[\"')\]\u2019\u201d])*(?:\s|$))",
        text or "") if part.strip()])


def _has_trailing_period(text: str) -> bool:
    return text.rstrip().rstrip(_TRAILING_CLOSERS).endswith(".")


def _truncate_sentences(text: str, limit: int) -> str:
    """Keep the first ``limit`` sentences, including their punctuation."""
    if limit <= 0:
        return ""
    text = text or ""
    seen = 0
    chunk_start = 0
    boundary = re.compile(
        r"[.!?]+(?=(?:[\"')\]\u2019\u201d])*(?:\s|$))")
    for match in boundary.finditer(text):
        if text[chunk_start:match.start()].strip():
            seen += 1
            if seen == limit:
                end = match.end()
                while end < len(text) and text[end] in _SENTENCE_CLOSERS:
                    end += 1
                return text[:end].strip()
        chunk_start = match.end()
    return text.strip()


def _truncate_words(text: str, limit: int) -> str:
    """Keep the first ``limit`` words and a trailing period when present."""
    if limit <= 0:
        return ""
    text = text or ""
    matches = list(_WORD_RE.finditer(text))
    if len(matches) <= limit:
        return text.strip()
    trimmed = text[:matches[limit - 1].end()].strip()
    if _has_trailing_period(text) and not trimmed.endswith("."):
        trimmed += "."
    return trimmed


def _dedupe(values: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    unique: list[str] = []
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        unique.append(value)
    return unique


def _int_value(check: dict, key: str) -> int | None:
    value = check.get(key)
    if isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return None


def _exact_words_candidate(prompt: str, check: dict) -> list[str]:
    count = _int_value(check, "count")
    if count is None or count <= 0:
        return []
    quoted = re.compile(
        r"(?<![\w])(?:\"([^\"\n]{1,300})\"|'([^'\n]{1,300})')(?![\w])")
    for match in quoted.finditer(prompt or ""):
        raw = match.group(1) if match.group(1) is not None else match.group(2)
        phrase = " ".join((raw or "").split())
        if phrase and len(_words(phrase)) == count:
            return [phrase]
    return []


def _sentence_repairs(answers: list[str], limit: int) -> list[str]:
    repaired: list[str] = []
    for answer in answers:
        if _sentence_count(answer) > limit:
            truncated = _truncate_sentences(answer, limit)
            if truncated:
                repaired.append(truncated)
    return repaired


def _word_repairs(answers: list[str], limit: int) -> list[str]:
    repaired: list[str] = []
    for answer in answers:
        if len(_words(answer)) > limit:
            truncated = _truncate_words(answer, limit)
            if truncated:
                repaired.append(truncated)
    return repaired


def _number_candidate(check: dict) -> list[str]:
    value = check.get("value")
    if isinstance(value, bool) or not isinstance(value, int):
        return []
    return [str(value)]


def _starts_with_repairs(answers: list[str]) -> list[str]:
    repaired: list[str] = []
    for answer in answers:
        normalized = normalize_starts_with(answer)
        if normalized:
            repaired.append(normalized)
    return repaired


def _lowercase_repairs(answers: list[str]) -> list[str]:
    repaired: list[str] = []
    for answer in answers:
        lowered = answer.lower()
        if lowered.strip() and lowered != answer:
            repaired.append(lowered)
    return repaired


def _bullet_repairs(answers: list[str], count: int) -> list[str]:
    """Keep only the first ``count`` bullet items and their continuations."""
    repaired: list[str] = []
    for answer in answers:
        matches = list(_BULLET_RE.finditer(answer))
        if len(matches) <= count:
            continue
        kept: list[str] = []
        items = 0
        started = False
        for line in answer.splitlines():
            if _BULLET_RE.match(line):
                items += 1
                if items > count:
                    break
                started = True
                kept.append(line)
            elif started:
                kept.append(line)
        trimmed = "\n".join(kept).strip()
        if trimmed:
            repaired.append(trimmed)
    return repaired


def _json_repairs(answers: list[str], keys: list[str]) -> list[str]:
    """Extract a JSON object carrying every requested key from each answer."""
    wanted = [str(key).lower() for key in keys if str(key).strip()]
    if not wanted:
        return []
    decoder = json.JSONDecoder()
    repaired: list[str] = []
    for answer in answers:
        text = answer or ""
        for match in re.finditer(r"\{", text):
            try:
                obj, _end = decoder.raw_decode(text[match.start():])
                if not isinstance(obj, dict):
                    continue
                present = {str(key).lower() for key in obj}
                if all(key in present for key in wanted):
                    repaired.append(json.dumps(obj, ensure_ascii=False))
            except RecursionError:
                break
            except (ValueError, TypeError):
                continue
    return repaired


def repair_candidates(prompt: str, parsed: tuple[str, dict] | None,
                      candidates: Iterable[str | None]) -> list[str]:
    """Return candidates plus deterministic repairs for ``parsed``.

    The originals always come first in their input order.  Repairs are appended
    afterwards, then exact duplicates are dropped while preserving first
    occurrence.  ``parsed`` is the ``(kind, check)`` tuple returned by
    :func:`atomzero.instruction_verifier.parse_check`; ``None`` or an
    unsupported kind leaves the candidates unchanged.
    """
    if candidates is None:
        raw: list = []
    elif isinstance(candidates, str):
        raw = [candidates]
    else:
        raw = list(candidates)
    answers = ["" if item is None else str(item) for item in raw]

    repaired: list[str] = []
    if parsed:
        try:
            kind, check = parsed
        except (TypeError, ValueError):
            kind, check = "", {}
        if not isinstance(check, dict):
            check = {}

        if kind == "exact_words":
            repaired = _exact_words_candidate(prompt, check)
        elif kind == "sentence_count":
            limit = _int_value(check, "count")
            if limit is not None and limit > 0:
                repaired = _sentence_repairs(answers, limit)
        elif kind == "max_words":
            limit = _int_value(check, "max_words")
            if limit is not None and limit > 0:
                repaired = _word_repairs(answers, limit)
        elif kind == "number_only":
            repaired = _number_candidate(check)
        elif kind == "starts_with":
            repaired = _starts_with_repairs(answers)
        elif kind == "lowercase":
            repaired = _lowercase_repairs(answers)
        elif kind == "bullet_count":
            count = _int_value(check, "count")
            if count is not None and count > 0:
                repaired = _bullet_repairs(answers, count)
        elif kind == "json_keys":
            keys = check.get("keys")
            if isinstance(keys, list):
                repaired = _json_repairs(answers, keys)
        # contains_all, unknown and unrecognised kinds: no candidate repair.

    return _dedupe(answers + repaired)
