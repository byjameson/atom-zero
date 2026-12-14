"""Whitespace, punctuation and case normalization."""

import re

WHITESPACE_RE = re.compile(r"\s+")


def collapse_spaces(text):
    """Collapse whitespace runs to one space and strip the ends."""
    return WHITESPACE_RE.sub(" ", text).strip()


def strip_punctuation(text):
    """Remove punctuation, keeping letters, digits and whitespace."""
    return "".join(char for char in text
                   if char.isalnum() or char.isspace())


def normalize(text):
    """Lowercase every word, strip punctuation and collapse whitespace."""
    cleaned = strip_punctuation(text)
    words = cleaned.split()
    normalized = []
    for word in words:
        normalized.append(word.lower())
    return " ".join(normalized)
