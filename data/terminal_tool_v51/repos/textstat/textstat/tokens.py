"""Tokenization helpers."""

import re

WORD_RE = re.compile(r"[A-Za-z']+")


def words(text):
    """Return lowercase word tokens without punctuation."""
    return [match.group(0).lower() for match in WORD_RE.finditer(text)]


def sentences(text):
    """Split text on ., ! and ? and drop empty pieces."""
    parts = re.split(r"[.!?]", text)
    return [part.strip() for part in parts if part.strip()]
