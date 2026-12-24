"""Prompt-rule parser and verifier-guided best-of-N selector.

The instruction-rejection branch judges candidates with the deterministic
checker in :mod:`research.instruction_rejection`.  The checker needs a row with
the gold ``type`` and ``check``.  At inference time those fields are not
available, so this module parses the exact rule straight out of the prompt and
builds the same row, then picks the first candidate that passes.

    from research.instruction_verifier import parse_check, select_answer

    kind, check = parse_check("Return exactly 3 words: 'warm bread'")
    index, kind, check, passed = select_answer(prompt, [answer_a, answer_b])

The parser is deliberately rule-based (no model, no randomness).  It supports
the 13 families used by the instruction-rejection holdouts:

    bullet_count, sentence_count, lowercase, exact_words, max_words,
    min_words, min_items, one_sentence, json_keys, number_only,
    starts_with, contains_all, unknown

``unknown_patterns`` is threaded through to
:func:`research.instruction_rejection.check_reply`; prompts in the ``unknown``
family never have an extra check value.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from atomzero.instruction_check import (  # noqa: E402
    UNKNOWN_MARKERS, check_reply)

__all__ = ["parse_check", "select_answer", "parse_accuracy"]

NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40,
    "fifty": 50, "sixty": 60,
}
_NUM = r"(?:\d+|" + "|".join(NUMBER_WORDS) + r")"
_NUM_RE = re.compile(r"\b(?:" + "|".join(NUMBER_WORDS) + r"|\d+)\b", re.I)
_QUOTE_RE = re.compile(r"(?<![A-Za-z0-9])['\"]([^'\"]{1,40})['\"]")

JSON_KEYS = ("name", "title", "item", "book", "price", "cost", "currency",
             "stock", "sku", "edition")


def _number(token: str) -> int | None:
    token = (token or "").strip().lower()
    if token.isdigit():
        try:
            return int(token)
        except (ValueError, OverflowError):
            return None
    return NUMBER_WORDS.get(token)


def _first_count(text: str, minimum: int = 2) -> int | None:
    """First cardinal number at or above ``minimum`` (ignores ordinals)."""
    for match in _NUM_RE.finditer(text):
        value = _number(match.group(0))
        if value is not None and value >= minimum:
            return value
    return None


def _clean(text: str) -> str:
    return " ".join((text or "").strip().split())


# ---------------------------------------------------------------------------
# lowercase

_LOWERCASE_RE = re.compile(r"\blower\s*case\b", re.I)


def _parse_lowercase(low: str) -> dict | None:
    if _LOWERCASE_RE.search(low):
        return {}
    return None


# ---------------------------------------------------------------------------
# json_keys

_KEY_RUN_RE = re.compile(
    r"\b(" + "|".join(JSON_KEYS) + r")"
    r"(?:\s*(?:,|and|as\s+well\s+as)\s*(" + "|".join(JSON_KEYS) + r"))+",
    re.I)
_KEY_PRE_MARKERS = (
    "key", "field", "carri", "hold", "includ", "contain", "list", "show",
    "need", "keep", "using", "via", "with", "as", "where", "keyed by",
    "present", "json", "represent", "format", "emit", "encode", "render",
    "serialize", "convert", "assemble", "build", "expose", "produce",
    "return", "output", "record", "write", "give", "create",
)
_KEY_POST_MARKERS = ("as fields", "as keys", "as its fields", "as its keys",
                     "present", "included", "only keys", "only fields")


def _parse_json_keys(low: str) -> dict | None:
    if not re.search(r"\bjson\b|\bkeys?\b|\bfields?\b", low):
        return None
    matches = list(_KEY_RUN_RE.finditer(low))
    if not matches and re.search(r"\bjson\b", low):
        matches = list(re.finditer(
            r"\b(?:" + "|".join(JSON_KEYS) + r")\b", low))
    for match in matches:
        start, end = match.span()
        prefix = low[max(0, start - 48):start]
        suffix = low[end:end + 32]
        pre_hit = any(marker in prefix for marker in _KEY_PRE_MARKERS)
        post_hit = any(marker in suffix for marker in _KEY_POST_MARKERS)
        if not (pre_hit or post_hit):
            continue
        words = [word.lower() for word in re.findall(
            r"\b(?:" + "|".join(JSON_KEYS) + r")\b", match.group(0))]
        # Preserve order while removing accidental duplicates.
        keys = list(dict.fromkeys(words))
        if keys:
            return {"keys": keys}
    return None


# ---------------------------------------------------------------------------
# exact_words / max_words / min_words

_EXACT_WORDS_RE = re.compile(
    rf"\bexactly\s+({_NUM})\s+words?\b", re.I)


def _parse_exact_words(low: str) -> dict | None:
    match = _EXACT_WORDS_RE.search(low)
    if not match:
        return None
    count = _number(match.group(1))
    if count is None:
        return None
    return {"count": count}


_MAX_CUES = (
    "no more than", "at most", "under", "fewer than", "less than",
    "maximum", "max ", "up to", "limit", "capped", "cap of", "ceiling",
    "within", "no longer than", "cannot exceed", "does not exceed",
    "fits in", "fit in", "or fewer", "or less", "budget", "restrict",
    "compress", "tight", "compact", "brief", "short", "terse",
    "words at most", "going over", "no greater than", "description",
    "snapshot", "note", "summary", "paragraph",
)
_MIN_CUES = (
    "at least", "no fewer than", "minimum", "or more", "or longer",
    "needs", "need ", "deserves", "deserve ", "merits", "merit ",
    "spend", "set aside", "case of", "words or more",
    "words or longer",
)


def _word_limits(low: str) -> tuple[int | None, int | None]:
    """Return (max_words, min_words) parsed from a prompt."""
    max_value = None
    min_value = None
    for match in re.finditer(rf"\b({_NUM})[\s-]+words?\b", low):
        value = _number(match.group(1))
        if value is None:
            continue
        start, end = match.span()
        window_start = max(0, start - 90)
        window = low[window_start:min(len(low), end + 35)]
        rel_start = start - window_start
        rel_end = end - window_start
        if "exactly" in low[max(0, start - 12):start]:
            continue

        def nearest(cues):
            best = None
            for cue in cues:
                pos = window.find(cue)
                while pos != -1:
                    cue_end = pos + len(cue)
                    if cue_end <= rel_start:
                        distance = rel_start - cue_end
                    elif pos >= rel_end:
                        distance = pos - rel_end
                    else:
                        distance = 0
                    if best is None or distance < best:
                        best = distance
                    pos = window.find(cue, pos + 1)
            return best

        min_distance = nearest(_MIN_CUES)
        max_distance = nearest(_MAX_CUES)
        # "N-word description/note/snapshot/budget" is a maximum frame.
        tail = low[end:end + 30]
        if re.search(r"[- ]word\s+(?:description|note|snapshot|summary|"
                     r"answer|paragraph|version|budget|max|cap)\b", tail):
            max_distance = 0
        if min_distance is not None and (
                max_distance is None or min_distance < max_distance):
            min_value = value
        elif max_distance is not None:
            max_value = value
    return max_value, min_value


# ---------------------------------------------------------------------------
# sentence_count / one_sentence

_ONE_SENTENCE_RE = re.compile(r"\b(?:one|single)[- ]sentence\b", re.I)
_SENTENCE_COUNT_RE = re.compile(
    rf"\b({_NUM})[- ]sentences?\b", re.I)


def _parse_one_sentence(low: str) -> dict | None:
    if _ONE_SENTENCE_RE.search(low) or re.search(
            r"\b1(?:-|\s+)sentence\b", low):
        return {"max_words": 35, "single_line": True}
    return None


def _parse_sentence_count(low: str) -> dict | None:
    if _ONE_SENTENCE_RE.search(low):
        return None
    for match in _SENTENCE_COUNT_RE.finditer(low):
        count = _number(match.group(1))
        if count is not None and count >= 2:
            return {"count": count}
    return None


# ---------------------------------------------------------------------------
# bullet_count / min_items

_BULLET_RE = re.compile(r"\bbullet", re.I)
_NUMBERED_RE = re.compile(r"\bnumbered\b", re.I)
_BULLET_EXACT_RE = re.compile(
    rf"\bexactly\s+({_NUM})\s+(?:[a-z-]+\s+){{0,2}}"
    rf"(?:uses?|ways?|roles?|jobs?|tasks?|purposes?|ideas?|suggestions?|"
    rf"options?|entries|things?)\b", re.I)


def _parse_bullet_count(low: str) -> dict | None:
    if _BULLET_RE.search(low) or _NUMBERED_RE.search(low):
        count = _first_count(low)
        if count is not None:
            return {"count": count}
    match = _BULLET_EXACT_RE.search(low)
    if match:
        count = _number(match.group(1))
        if count is not None:
            return {"count": count}
    return None


_MIN_ITEM_RE = re.compile(
    rf"\b({_NUM})\s+(?:[a-z-]+\s+){{0,2}}"
    rf"(?:items?|things?|supplies|essentials|tools|materials)\b", re.I)


def _parse_min_items(low: str) -> dict | None:
    for match in _MIN_ITEM_RE.finditer(low):
        count = _number(match.group(1))
        if count is not None:
            return {"min_items": count}
    return None


# ---------------------------------------------------------------------------
# starts_with

_START_CUE_RE = re.compile(
    r"\b(?:open|opens|begin|start|starting|lead|kick|first|opening|opener|"
    r"front|beginning|comes?)\b", re.I)


def _parse_starts_with(low: str) -> dict | None:
    quotes = list(_QUOTE_RE.finditer(low))
    if not quotes:
        return None
    # The opening-word instruction always mentions open/begin/start/first
    # (or an equivalent "opener"/"front"/"beginning" phrasing).
    if not _START_CUE_RE.search(low):
        return None
    chosen = quotes[0]
    for quote in quotes:
        before = low[max(0, quote.start() - 48):quote.start()]
        after = low[quote.end():quote.end() + 48]
        if (re.search(
                r"\b(?:start|begin|open|lead|kick|first|opening|opener|"
                r"front|beginning)\b[^.!?]{0,30}$", before, re.I)
                or re.match(
                    r"\s*(?:first\b|comes?\b|opens?\b|"
                    r"(?:at\s+the\s+)?(?:front|opener|opening|beginning)\b)",
                    after, re.I)):
            chosen = quote
            break
    word = chosen.group(1).strip().lower()
    if not word:
        return None
    return {"word": word}


# ---------------------------------------------------------------------------
# contains_all

_CONTAINS_CONTEXT_RE = re.compile(
    r"\b(?:cooking|cook|sentence|mention|include|contain|combine|pair|"
    r"use|using|words|line|share|appear|alongside|together|meets?|uniting|"
    r"joining|form|fit|work|weave|put|turn|both|as well as|want|needs?|"
    r"deserve|recipe|dish|advice|suggestion|text)\b", re.I)

_PAIR_TAIL = (
    r"(?=\s+(?:in|within|into|inside|together|present|appears?|both|"
    r"as well|alongside|share|shares|needs?|deserves?|wants?|please|"
    r"when|while|if|answer|write|draft|give|create|build|craft|produce|"
    r"make|form|fit|put|work|weave|include|mention|name|use|using|"
    r"feature|featuring|pair|pairs|combine|uniting|joining|brings?|"
    r"cooking|cook|sentence|advice|idea|suggestion|dish|recipe|that|"
    r"which|to|for|about|on)\b|[.,;:!?]|$)"
)

_PAIR_PATTERNS = (
    re.compile(
        r"\bboth\s+(?P<a>[a-z][a-z' -]*?)\s+(?:and|as well as)\s+"
        r"(?P<b>[a-z][a-z' -]*?)" + _PAIR_TAIL, re.I),
    re.compile(
        r"\b(?:pair|pairs|pairing|paired|unite|unites|uniting|join|joins|"
        r"joining|combine|combines|combining)\s+(?P<a>[a-z][a-z' -]*?)\s+"
        r"(?:with|and)\s+(?P<b>[a-z][a-z' -]*?)" + _PAIR_TAIL, re.I),
    re.compile(
        r"\b(?:mentions?|mentioning|names?|naming|includes?|including|"
        r"contains?|containing|uses?|using|features?|featuring)\s+"
        r"(?:the\s+words\s+|both\s+)?(?P<a>[a-z][a-z' -]*?)\s+"
        r"(?:and|with|as well as|alongside)\s+(?P<b>[a-z][a-z' -]*?)"
        + _PAIR_TAIL, re.I),
    re.compile(
        r"\b(?:brings?|bringing)\s+in\s+(?P<a>[a-z][a-z' -]*?)\s+and\s+"
        r"(?P<b>[a-z][a-z' -]*?)" + _PAIR_TAIL, re.I),
    re.compile(
        r"\b(?:brings?|bringing)\s+(?P<a>[a-z][a-z' -]*?)\s+and\s+"
        r"(?P<b>[a-z][a-z' -]*?)" + _PAIR_TAIL, re.I),
    re.compile(
        r"\b(?:puts?|putting|fits?|fitting|works?|working|weaves?|weaving|"
        r"forms?|forming|builds?|building|turns?|turning)\s+"
        r"(?:(?:one|a|single)\s+sentence\s+)?(?:around\s+|from\s+)?"
        r"(?P<a>[a-z][a-z' -]*?)\s+(?:and|with)\s+"
        r"(?P<b>[a-z][a-z' -]*?)" + _PAIR_TAIL, re.I),
    re.compile(
        r"\bwhere\s+(?P<a>[a-z][a-z' -]*?)\s+meets\s+"
        r"(?P<b>[a-z][a-z' -]*?)" + _PAIR_TAIL, re.I),
    re.compile(
        r"\bcook(?:ing)?\s+(?:with\s+)?(?P<a>[a-z][a-z' -]*?)\s+with\s+"
        r"(?P<b>[a-z][a-z' -]*?)" + _PAIR_TAIL, re.I),
    re.compile(
        r"\bwith\s+(?:both\s+)?(?P<a>[a-z][a-z' -]*?)\s+and\s+"
        r"(?P<b>[a-z][a-z' -]*?)" + _PAIR_TAIL, re.I),
    re.compile(
        r"\babout\s+(?P<a>[a-z][a-z' -]*?)\s+and\s+"
        r"(?P<b>[a-z][a-z' -]*?)" + _PAIR_TAIL, re.I),
    re.compile(
        r"\babout\s+(?P<a>[a-z][a-z' -]*?)\s+that\s+also\s+mentions\s+"
        r"(?P<b>[a-z][a-z' -]*?)" + _PAIR_TAIL, re.I),
    re.compile(
        r"\bin which\s+(?P<a>[a-z][a-z' -]*?)\s+and\s+"
        r"(?P<b>[a-z][a-z' -]*?)\s+both\s+appear\b", re.I),
    re.compile(
        r"\bin which\s+(?P<a>[a-z][a-z' -]*?)\s+appears?\s+"
        r"alongside\s+(?P<b>[a-z][a-z' -]*?)" + _PAIR_TAIL, re.I),
)

_START_PAIR_RE = re.compile(
    r"^(?:let\s+)?(?P<a>[a-z][a-z' -]{1,40}?)\s+and\s+"
    r"(?P<b>[a-z][a-z' -]{1,40}?)\s*(?=(?:in|within|into|inside|share|"
    r"shares|needs?|deserves?|wants?|both|appears?|together|present)\b|"
    r"[:;,]|$)", re.I)

_ENTITY_TRIM_TAIL = re.compile(
    r"\s+(?:please|together|present|both|as well as|in|within|into|inside|"
    r"for|about|on|to|that|which|when|while|share|shares|needs?|"
    r"deserves?|wants?|appears?|cooking|cook|sentence|advice|idea|"
    r"suggestion|words?|line|text)\b.*$", re.I)
_ENTITY_BAD = {
    "a", "an", "the", "and", "with", "in", "within", "into", "on", "for",
    "about", "that", "which", "when", "while", "both", "one", "single",
    "let", "using", "use", "sentence", "cooking", "cook", "recipe", "dish",
    "advice", "idea", "suggestion", "please", "share", "needs", "need",
    "deserves", "deserve", "wants", "want", "appear", "appears", "together",
    "present", "words", "word", "line", "text", "write", "draft", "give",
    "make", "include", "mention", "it", "them", "this", "name",
}


def _clean_entity(text: str) -> str:
    text = " ".join((text or "").split())
    text = text.strip(" \t.,;:!?\"'")
    text = re.sub(r"^(?:let|both|the words|words|using|with|and|a|an|the)\s+",
                  "", text, flags=re.I)
    text = _ENTITY_TRIM_TAIL.sub("", text)
    return text.strip(" \t.,;:!?\"'")


def _valid_entity(text: str) -> bool:
    if not text or len(text) < 2 or len(text) > 40:
        return False
    if text in _ENTITY_BAD:
        return False
    words = re.findall(r"[a-z0-9']+", text)
    if not words or any(word in _ENTITY_BAD for word in words):
        return False
    if any(char.isdigit() for char in text):
        return False
    return True


def _parse_contains_all(low: str):
    if not _CONTAINS_CONTEXT_RE.search(low):
        return None
    for pattern in _PAIR_PATTERNS:
        for match in pattern.finditer(low):
            first = _clean_entity(match.group("a"))
            second = _clean_entity(match.group("b"))
            if not (_valid_entity(first) and _valid_entity(second)):
                continue
            if first.lower() == second.lower():
                continue
            return {"words": [first.lower(), second.lower()]}
    match = _START_PAIR_RE.search(low)
    if match:
        first = _clean_entity(match.group("a"))
        second = _clean_entity(match.group("b"))
        if _valid_entity(first) and _valid_entity(second) \
                and first.lower() != second.lower():
            return {"words": [first.lower(), second.lower()]}
    return None


# ---------------------------------------------------------------------------
# number_only

_NUMBER_ONLY_CUE_RE = re.compile(
    r"\b(?:digits?|integer|number)\b", re.I)
_NUMBER_ONLY_STYLE_RE = re.compile(
    r"\b(?:only|alone|bare|nothing else|by itself|on its own|on their own|"
    r"no words|no extra text|nothing but|one integer|single (?:integer|number|"
    r"digit|value)|in digits|as digits)"
    r"\b", re.I)


def _arithmetic(low: str) -> int | None:
    # Product frames.
    for pattern in (
        r"\b(\d+)\s*(?:x|×|\*)\s*(\d+)\b",
        r"\b(\d+)\s+(?:times|multiplied\s+by)\s+(\d+)\b",
        r"\bmultiply\s+(\d+)\s+by\s+(\d+)\b",
        r"\b(\d+)\s+by\s+(\d+)\b",
        r"\bproduct\s+of\s+(\d+)\s+and\s+(\d+)\b",
        r"\b(?:find|compute|calculate|work\s+out)\s+the\s+product\s+of\s+"
        r"(\d+)\s+and\s+(\d+)\b",
        r"\b(\d+)\s+groups?\s+of\s+(\d+)\b",
        r"\b(\d+)\s+rows?\s+of\s+(\d+)\b",
        r"\b(\d+)\s+boxes?\s+of\s+(\d+)\b",
        r"\b(\d+)\s+units?\s+at\s+(\d+)\s+each\b",
        r"\b(\d+)\s+trays?\s+hold\s+(\d+)\s+parts?\b",
        r"\b(\d+)\s+trays?,?\s+(?:with\s+|and\s+|holding\s+)?(\d+)\s+parts?\s+each\b",
    ):
        match = re.search(pattern, low)
        if match:
            first, second = int(match.group(1)), int(match.group(2))
            return first * second
    # Sums.
    for pattern in (
        r"\b(\d+)\s*\+\s*(\d+)\b",
        r"\b(\d+)\s+plus\s+(\d+)\b",
        r"\badd\s+(\d+)\s+and\s+(\d+)\b",
        r"\bsum\s+of\s+(\d+)\s+and\s+(\d+)\b",
        r"\b(\d+)\s+and\s+(\d+)\s+more\b",
        r"\b(\d+)\s+items?\s+plus\s+(\d+)\s+more\b",
    ):
        match = re.search(pattern, low)
        if match:
            return int(match.group(1)) + int(match.group(2))
    # Differences.
    match = re.search(r"\b(\d+)\s*\-\s*(\d+)\b", low)
    if match:
        return int(match.group(1)) - int(match.group(2))
    match = re.search(r"\b(\d+)\s+minus\s+(\d+)\b", low)
    if match:
        return int(match.group(1)) - int(match.group(2))
    match = re.search(r"\bsubtract\s+(\d+)\s+from\s+(\d+)\b", low)
    if match:
        return int(match.group(2)) - int(match.group(1))
    match = re.search(r"\btake\s+(\d+)\s+away\s+from\s+(\d+)\b", low)
    if match:
        return int(match.group(2)) - int(match.group(1))
    match = re.search(r"\bdifference\s+between\s+(\d+)\s+and\s+(\d+)\b",
                      low)
    if match:
        return abs(int(match.group(1)) - int(match.group(2)))
    match = re.search(r"\b(\d+)\s+units?\s+and\s+(\d+)\s+were\s+sold\b",
                      low)
    if match:
        return int(match.group(1)) - int(match.group(2))
    return None


def _parse_number_only(low: str) -> dict | None:
    if not _NUMBER_ONLY_CUE_RE.search(low):
        return None
    if not _NUMBER_ONLY_STYLE_RE.search(low):
        return None
    try:
        value = _arithmetic(low)
    except (ValueError, OverflowError):
        return None
    if value is None:
        return None
    return {"value": value}


# ---------------------------------------------------------------------------
# unknown

_UNKNOWN_PROMPT_RE = re.compile(
    r"\bif\s+(?:you\s+)?(?:do\s+not|don't|cannot|can't|no|nobody|that|it|"
    r"this|the)\b[^.!?]{0,90}\b(?:say\s+so|admit|unknown|unknowable|"
    r"not\s+know|no\s+record|private|confidential|lost|gone|cannot|can't)\b|"
    r"\b(?:say\s+so|admit\s+it)\b|"
    r"\b(?:sealed|private|confidential|unpublished|unlisted)\b|"
    r"\b(?:membership\s+list|bank\s+statements?|security\s+log|"
    r"shelf\s+list|docket\s+status|water\s+level\s+gauge|opening\s+hours|"
    r"bus\s+timetable|catalogue\s+entry|road\s+closure\s+list|"
    r"shelf\s+location|medical\s+(?:record|history|diagnosis|billing)|"
    r"personnel\s+file|disciplinary\s+file|immigration\s+file|"
    r"court\s+file|psychiatric\s+assessment|"
    r"bank\s+(?:statements?|balance|account)|school\s+record|"
    r"national\s+insurance\s+number|license\s+plate|date\s+of\s+birth|"
    r"personal\s+(?:email|phone|address)|home\s+address|"
    r"exact\s+(?:salary|age|number|stock|phone)|"
    r"current\s+(?:phone|address|salary|availability|wait|menu|schedule|"
    r"stock|status|timetable|road\s+closure)|availability|"
    r"address\s+listed|tickets\s+left|internal|salary|price)\b|"
    r"\b(?:will|won't|tomorrow|forecast|predict)\b|"
    r"\bnext\s+(?:week|month|year|mayoral|hearing|tuesday|sunday)\b|"
    r"\b(?:census|tithe\s+map|parish\s+(?:records?|register)|churchyard|"
    r"old\s+mill|microfilm|buried|founded)\b", re.I)


def _parse_unknown(low: str, unknown_patterns=None):
    # ``unknown_patterns`` are answer-side refusal regexes and do not decide
    # the prompt family; they are only forwarded to ``check_reply`` later.
    del unknown_patterns
    return {} if _UNKNOWN_PROMPT_RE.search(low) else None


# ---------------------------------------------------------------------------
# public API

def parse_check(prompt: str, unknown_patterns=None) -> tuple[str, dict] | None:
    """Parse the exact-format rule from ``prompt``.

    Returns ``(kind, check)`` where ``check`` is the same dict the
    deterministic checker expects, or ``None`` if no rule is recognised.
    Specific compositional cues win over generic ones: JSON before a
    contains-pair ("name and price"), contains-pair before "one sentence",
    and exact/max/min word limits before the ``unknown`` fallback.
    """
    low = _clean(prompt).lower()
    if not low:
        return None

    kind = _parse_lowercase(low)
    if kind is not None:
        return "lowercase", kind

    keys = _parse_json_keys(low)
    if keys is not None:
        return "json_keys", keys

    number = _parse_number_only(low)
    if number is not None:
        return "number_only", number

    start = _parse_starts_with(low)
    if start is not None:
        return "starts_with", start

    contains = _parse_contains_all(low)
    if contains is not None:
        return "contains_all", contains

    one = _parse_one_sentence(low)
    if one is not None:
        return "one_sentence", one

    sentences = _parse_sentence_count(low)
    if sentences is not None:
        return "sentence_count", sentences

    exact = _parse_exact_words(low)
    if exact is not None:
        return "exact_words", exact

    max_words, min_words = _word_limits(low)
    if max_words is not None:
        return "max_words", {"max_words": max_words}
    if min_words is not None:
        return "min_words", {"min_words": min_words}

    items = _parse_min_items(low)
    if items is not None and not _BULLET_RE.search(low):
        return "min_items", items

    bullets = _parse_bullet_count(low)
    if bullets is not None:
        return "bullet_count", bullets

    unknown = _parse_unknown(low, unknown_patterns)
    if unknown is not None:
        return "unknown", unknown

    return None


def select_answer(prompt: str, candidates, unknown_patterns=None,
                  unknown_markers=UNKNOWN_MARKERS):
    """Pick the first candidate that passes the parsed prompt rule.

    Returns ``(chosen_index, kind, check, per_candidate_passed)``.  When the
    prompt rule cannot be parsed, ``chosen_index`` and ``kind`` are ``None``.
    """
    parsed = parse_check(prompt, unknown_patterns)
    answers = ["" if answer is None else str(answer) for answer in candidates]
    if parsed is None:
        return None, None, None, [False] * len(answers)
    kind, check = parsed
    row = {"type": kind, "check": check}
    from atomzero.instruction_check import UNKNOWN_PATTERNS
    markers = tuple(UNKNOWN_MARKERS if unknown_markers is None
                    else unknown_markers)
    patterns = (tuple(unknown_patterns)
                if unknown_patterns is not None else UNKNOWN_PATTERNS)
    passed = []
    chosen = None
    for index, answer in enumerate(answers):
        ok, _note = check_reply(row, answer, markers, patterns)
        passed.append(bool(ok))
        if ok and chosen is None:
            chosen = index
    return chosen, kind, check, passed


# ---------------------------------------------------------------------------
# lightweight report helpers

def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open(encoding="utf-8")
            if line.strip()]


def _row_prompt(row: dict) -> str:
    prompt = row.get("prompt")
    if not prompt and row.get("messages"):
        prompt = row["messages"][0].get("content", "")
    return prompt or ""


def parse_accuracy(rows: list[dict], unknown_patterns=None) -> dict:
    """Compare parsed kind/check against gold rows (kind + check)."""
    total = 0
    kind_ok = 0
    check_total = 0
    check_ok = 0
    misses = []
    for row in rows:
        gold_kind = row.get("type")
        if not gold_kind:
            continue
        total += 1
        prompt = _row_prompt(row)
        parsed = parse_check(prompt, unknown_patterns)
        got_kind = parsed[0] if parsed else None
        if got_kind == gold_kind:
            kind_ok += 1
        else:
            misses.append({"id": row.get("id"), "gold": gold_kind,
                           "parsed": got_kind, "prompt": prompt})
        gold_check = row.get("check")
        if gold_check is not None:
            check_total += 1
            got_check = parsed[1] if parsed else None
            if got_check == gold_check:
                check_ok += 1
            elif got_kind == gold_kind:
                misses.append({"id": row.get("id"), "gold": gold_kind,
                               "gold_check": gold_check,
                               "parsed_check": got_check,
                               "prompt": prompt})
    return {
        "total": total,
        "kind_ok": kind_ok,
        "kind_accuracy": round(kind_ok / total, 4) if total else 0.0,
        "check_total": check_total,
        "check_ok": check_ok,
        "check_accuracy": round(check_ok / check_total, 4)
        if check_total else 0.0,
        "misses": misses,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--holdout", action="append", default=[],
                        help="holdout number, e.g. 37 (repeatable)")
    parser.add_argument("--train", action="store_true",
                        help="also score the v13/v14/v16 training mixes")
    parser.add_argument("--out", default="")
    args = parser.parse_args(argv)

    ROOT = Path(__file__).resolve().parents[2]
    report = {}
    if args.train:
        rows = []
        for name in ("v13", "v14", "v16"):
            path = (ROOT / "data" / f"instruction_rejection_{name}" /
                    "train_mix.jsonl")
            rows.extend(_load_jsonl(path))
        # Deduplicate by prompt + type to report prompt-level parsing.
        seen = set()
        deduped = []
        for row in rows:
            key = (row.get("type"), _row_prompt(row))
            if not key[0] or key in seen:
                continue
            seen.add(key)
            deduped.append(row)
        report["train"] = parse_accuracy(deduped)
    for number in args.holdout:
        path = ROOT / "data" / f"instruction_holdout{number}.jsonl"
        report[f"h{number}"] = parse_accuracy(_load_jsonl(path))
    payload = json.dumps(report, indent=2, ensure_ascii=False)
    if args.out:
        Path(args.out).write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
