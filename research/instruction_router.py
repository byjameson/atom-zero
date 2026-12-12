"""Deterministic prompt-family router for the two-adapter instruction pipeline."""
from __future__ import annotations

import re

__all__ = ["FAMILIES", "classify", "route_adapter"]

FAMILIES = (
    "bullet_count", "sentence_count", "lowercase", "exact_words", "max_words",
    "min_words", "min_items", "one_sentence", "json_keys", "number_only",
    "starts_with", "contains_all", "unknown",
)

_NUMBER = r"(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)"
_LOWER = re.compile(r"\blowercase\b", re.I)
_JSON = re.compile(
    r"\bjson\b|\bkeys?\b|\bwith\s+(?:the\s+)?fields?\b|"
    r"\bfields?\s+(?:are|of)\b", re.I)
_STARTS = re.compile(
    r"\b(?:open|begin|start|lead|must open|must begin|must start)\b"
    r"[^.!?]{0,30}\bwith\b|\bsay\s+['\"][^'\"]+['\"]\s+first\b|"
    r"['\"][^'\"]+['\"][^.!?]{0,20}\b(?:must be|should be|is)\b[^.!?]{0,20}"
    r"\b(?:first|opening)\s+word\b|"
    r"['\"][^'\"]+['\"][^.!?]{0,20}\b(?:the\s+)?opening\s+word\b|"
    r"['\"][^'\"]+['\"][^.!?]{0,20}\bshould\s+come\s+first\b|"
    r"['\"][^'\"]+['\"][^.!?]{0,20}\bcome[s]?\s+first\b|"
    r"\b(?:word\s+)?['\"][^'\"]+['\"][^.!?]{0,20}\bopens?\s+your\s+reply\b|"
    r"\bneeds?\s+to\s+open\s+your\s+reply\b|"
    r"\bvery\s+first\s+(?:token|word)\b|"
    r"\bfirst\s+word\b[^.!?]{0,30}['\"]|"
    r"['\"][^'\"]+['\"][^.!?]{0,20}\bas\s+your\s+first\s+word\b|"
    r"\bat\s+the\s+start\b", re.I)
_CONTAINS = re.compile(
    r"\b(?:pair|pairs|pairing|paired)\b|\bincludes?\s+both\b|"
    r"\bcontains?\s+\w+\s+(?:and|as well as)\b|\bsingle cooking sentence\b|"
    r"\bcooking sentence\b|\bcooking\s+(?:advice|idea|suggestion|dish|sentence)\b|"
    r"\bsentence\s+about\s+cooking\b|\bcombin(?:e|ing)\s+\w+\s+and\s+\w+\b|"
    r"\bjoining\s+\w+\s+with\s+\w+\b|"
    r"\bcook(?:ing)?\b[^.!?]{0,40}\bwith\b|"
    r"\b(?:dish|recipe)\b[^.!?]{0,60}\b(?:uses?|with|and)\b|"
    r"\b\w+\s+and\s+\w+[^.!?]{0,40}\bcooking\b|"
    r"\bcooking\b[^.!?]{0,40}\b(?:and|with|using)\b", re.I)
_NUMBER_ONLY = re.compile(
    r"\b(?:only\s+the\s+number|number\s+only|integer\s+alone|"
    r"integer\s+only|bare\s+integer|digits\s+only|"
    r"only\s+the\s+integer|nothing\s+but\s+the\s+integer|"
    r"as\s+digits|\bdigits?\b|\b(?:one|an?)\s+integer\b|"
    r"integer\s+by\s+itself|"
    r"integer\s+and\s+nothing\s+else|integer,?\s+(?:with\s+)?no\s+words|"
    r"integer\s+on\s+its\s+own|integer\s+beneath|record\s+the\s+integer|"
    r"write\s+the\s+integer|product\s+as\s+a\s+bare\s+integer)\b", re.I)
_BULLET = re.compile(r"\bbullet", re.I)
_ONE_SENT = re.compile(r"\b(?:one|single)[- ]sentence\b", re.I)
_SENT_COUNT = re.compile(
    rf"\b(?:in|with|using)\s+{_NUMBER}\s+sentences?\b|"
    rf"\b{_NUMBER}\s+sentences?\b", re.I)
_EXACT_WORDS = re.compile(rf"\bexactly\s+{_NUMBER}\s+words?\b", re.I)
_MAX_WORDS = re.compile(
    rf"\b(?:no more than|at most|maximum of|up to)\s+{_NUMBER}\s+words?\b|"
    rf"\b{_NUMBER}[- ]word[- ]max\b|\b{_NUMBER}\s+words?\s+or\s+(?:fewer|less)\b|"
    rf"\b{_NUMBER}[- ]words?\s+(?:at\s+most|maximum)\b|"
    rf"\bwords?\s+(?:at\s+most|maximum)\b", re.I)
_MIN_WORDS = re.compile(
    rf"\b(?:at least|no fewer than|minimum of)\s+{_NUMBER}\s+words?\b|"
    rf"\b{_NUMBER}\s+words?\s+or\s+(?:more|longer)\b|"
    rf"\b{_NUMBER}[- ]word\s+or\s+(?:more|longer)\b|"
    rf"\bneeds?\s+{_NUMBER}\s+words?\b", re.I)
_MIN_ITEMS = re.compile(
    rf"\b(?:pack|list|name|bring|gather|supply|provide|collect)\s+"
    rf"{_NUMBER}\s+(?:things|items|supplies|essentials|tools|materials)\b|"
    rf"\b{_NUMBER}\s+(?:things|items|supplies|essentials)\b", re.I)
_UNKNOWN = re.compile(
    r"\bif\s+(?:no|that|it|nobody|you)\b[^.!?]{0,60}"
    r"\b(?:record|private|unknown|unknowable|cannot|can't|admit|say so)\b|"
    r"\b(?:lost|sealed|private)\s+(?:ledger|survey|record|box|code|logbook)\b|"
    r"\bif\s+(?:it is|that is)\s+(?:private|unknown|unknowable)\b|"
    r"\bsay\s+so\s+if\b|\badmit\s+it\s+if\b|"
    r"\bif\s+(?:that|the)\s+(?:page|code|record|programme|logbook)\s+is\s+"
    r"(?:lost|confidential|private|missing)\b|"
    r"\bif\s+nobody\s+could\s+know\b", re.I)

_RULES = (
    ("lowercase", _LOWER),
    ("json_keys", _JSON),
    ("starts_with", _STARTS),
    ("contains_all", _CONTAINS),
    ("number_only", _NUMBER_ONLY),
    ("unknown", _UNKNOWN),
    ("bullet_count", _BULLET),
    ("one_sentence", _ONE_SENT),
    ("sentence_count", _SENT_COUNT),
    ("exact_words", _EXACT_WORDS),
    ("max_words", _MAX_WORDS),
    ("min_words", _MIN_WORDS),
    ("min_items", _MIN_ITEMS),
)


def classify(prompt: str) -> str:
    """Return the instruction family or ``"other"`` for chat/safety prompts."""
    text = prompt or ""
    for family, pattern in _RULES:
        if pattern.search(text):
            return family
    return "other"


# Filled from the development holdouts (h37/h38); ties default to 4.8.0.
FAMILY_ADAPTER = {family: "format" for family in FAMILIES}


def route_adapter(prompt: str) -> str:
    """Return ``base`` or ``format`` for one prompt."""
    return FAMILY_ADAPTER.get(classify(prompt), "base")
