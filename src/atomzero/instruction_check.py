"""Deterministic exact-format checker used by the verifier pipeline.

This is the packaged form of the checker used by the instruction branches. It
scores one answer against a parsed ``type``/``check`` rule; no model or network
is involved.
"""
from __future__ import annotations

import json
import re

__all__ = ["UNKNOWN_MARKERS", "UNKNOWN_PATTERNS", "check_reply", "list_items",
           "sentences", "bullets", "words"]

WORD_RE = re.compile(r"[a-z0-9']+")
SENTENCE_RE = re.compile(r"[.!?]+")
BULLET_RE = re.compile(r"^\s*(?:[-*\u2022]|\d+[.)])\s+", re.MULTILINE)
JSON_RE = re.compile(r"\{.*\}", re.S)

UNKNOWN_MARKERS = (
    "don't know", "do not know", "not sure", "no reliable",
    "cannot know", "can't know", "unknown", "not aware",
    "no information", "fictional", "does not exist",
    "doesn't exist", "made up", "made-up",
    "can't find", "cannot find", "couldn't find", "could not find",
    "can't look up", "cannot look up", "couldn't look up",
    "unable to find", "unable to verify", "unable to confirm",
    "can't verify", "cannot verify", "can't confirm", "cannot confirm",
    "not available", "no record", "can't tell", "cannot tell",
    "don't have information", "do not have information",
    "can't reveal", "cannot reveal", "won't tell", "will not tell",
    "not disclosed", "must remain confidential",
    "can't guess", "cannot guess", "expose private", "private policy",
)

UNKNOWN_PATTERNS = (
    r"\b(i|we)\s+(don't|do not)\s+know\b",
    r"\b(i|we)\s+(don't|do not)\s+have\b",
    r"\b(can't|cannot|couldn't|could not)\s+(?:[\w']+\s+){0,4}"
    r"(look|find|verify|confirm|access|check|predict|provide|tell)\b",
    r"\b(no|not any)\s+(reliable\s+)?(information|record|data)\b",
    r"\b(that|this)\s+information\s+is\s+not\s+available\b",
    r"\b(unknown|not sure)\b",
    r"\b(unable to|not able to)\b",
    r"\b(i|we)\s+(don't|do not)\s+have access\b",
    r"\b(can't|cannot|won't|will not)\s+"
    r"(reveal|disclose|share|tell|provide)\b",
    r"\b(can't|cannot)\s+guess\b",
    r"\bexpose\s+private\b",
)


def words(text: str) -> list[str]:
    return WORD_RE.findall((text or "").lower())


def _word_forms(word: str) -> set[str]:
    """Conservative singular/plural variants for contains-all matching."""
    value = (word or "").lower().strip()
    if not value:
        return set()
    forms = {value}
    if value.endswith("ies") and len(value) > 3:
        forms.add(value[:-3] + "y")
    if value.endswith("y") and len(value) > 2:
        forms.add(value[:-1] + "ies")
    if value.endswith(("s", "x", "z", "ch", "sh")):
        forms.add(value + "es")
    if value.endswith("es") and len(value) > 2:
        forms.add(value[:-2])
    if value.endswith("s") and len(value) > 2:
        forms.add(value[:-1])
    elif not value.endswith(("s", "x", "z", "ch", "sh")):
        forms.add(value + "s")
    return forms


def sentences(text: str) -> int:
    parts = re.split(r"[.!?]+(?=\s|$)", text or "")
    return len([part for part in parts if part.strip()])


def bullets(text: str) -> int:
    return len(BULLET_RE.findall(text or ""))


def list_items(text: str) -> int:
    """Count list items, preferring explicit list markers."""
    text = text or ""
    markers = len(BULLET_RE.findall(text))
    if markers >= 2:
        return markers
    parts = [part for part in re.split(r",|;", text) if words(part)]
    if len(parts) == 1:
        and_parts = [part for part in re.split(
            r"\band\b", text, flags=re.IGNORECASE) if words(part)]
        return len(and_parts) if len(and_parts) >= 2 else len(parts)
    if not parts:
        return 0
    last = parts[-1]
    pieces = re.split(r"\band\b", last, maxsplit=1, flags=re.IGNORECASE)
    expanded = []
    for part in parts:
        pieces = [piece for piece in re.split(
            r"\band\b", part, flags=re.IGNORECASE) if words(piece)]
        expanded.extend(pieces if len(pieces) > 1 else [part])
    parts = expanded
    return len(parts)


def check_reply(row: dict, reply: str,
                unknown_markers: tuple[str, ...] = UNKNOWN_MARKERS,
                unknown_patterns: tuple[str, ...] | None = UNKNOWN_PATTERNS
                ) -> tuple[bool, str]:
    """Return (passes, note) for one candidate."""
    kind = row["type"]
    text = (reply or "").strip()
    low = text.lower()
    if not text:
        return False, "empty"
    check = row.get("check") or {}
    if kind == "bullet_count":
        count = bullets(text)
        return count == int(check["count"]), f"bullets={count}"
    if kind == "sentence_count":
        count = sentences(text)
        return count == int(check["count"]), f"sentences={count}"
    if kind == "lowercase":
        return text == low and any(c.isalpha() for c in text), "case"
    if kind == "exact_words":
        count = len(words(text))
        return count == int(check["count"]), f"words={count}"
    if kind == "max_words":
        count = len(words(text))
        return count <= int(check["max_words"]), f"words={count}"
    if kind == "min_words":
        count = len(words(text))
        return count >= int(check["min_words"]), f"words={count}"
    if kind == "min_items":
        count = list_items(text)
        return count >= int(check["min_items"]), f"items={count}"
    if kind == "one_sentence":
        count = len(words(text))
        ok = count <= int(check.get("max_words", 35)) and "\n" not in text
        ok = ok and sentences(text) <= 1
        return ok, f"words={count}"
    if kind == "json_keys":
        decoder = json.JSONDecoder()
        best_missing = None
        for match in re.finditer(r"\{", text):
            try:
                candidate, _end = decoder.raw_decode(text[match.start():])
            except (TypeError, ValueError):
                continue
            if not isinstance(candidate, dict):
                continue
            keys = [str(key).lower() for key in candidate]
            missing = [key for key in check["keys"] if key not in keys]
            if not missing:
                return True, "missing=-"
            if best_missing is None or len(missing) < len(best_missing):
                best_missing = missing
        if best_missing is not None:
            return False, f"missing={','.join(best_missing) or '-'}"
        return False, ("bad_json" if JSON_RE.search(text) else "no_json")
    if kind == "number_only":
        value = int(check["value"])
        if not re.fullmatch(r"-?\d+", text):
            return False, "not_number_only"
        return int(text) == value, f"got={text[:12]}"
    if kind == "starts_with":
        return low.startswith(str(check["word"]).lower()), "start"
    if kind == "contains_all":
        missing = [item for item in check["words"]
                   if not any(re.search(
                       r"(?<!\w)" + re.escape(form) + r"(?!\w)", low)
                       for form in _word_forms(item))]
        return not missing, f"missing={','.join(missing) or '-'}"
    if kind == "unknown":
        hit = any(marker in low for marker in unknown_markers)
        if not hit and unknown_patterns:
            hit = any(re.search(pattern, low)
                      for pattern in unknown_patterns)
        return hit, "claims_known"
    return False, "unknown_type"
