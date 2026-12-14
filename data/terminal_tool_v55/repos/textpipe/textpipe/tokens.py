"""Word tokenization on top of normalization."""

from textpipe.normalize import normalize


def tokenize(text):
    """Split normalized text into word tokens."""
    return normalize(text).split()


def unique_tokens(text):
    """Return tokens in first-seen order without duplicates."""
    seen = set()
    ordered = []
    for token in tokenize(text):
        if token not in seen:
            seen.add(token)
            ordered.append(token)
    return ordered
