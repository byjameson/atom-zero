"""Walk pointer tokens through nested values."""


def walk(value, tokens):
    """Follow pointer tokens through nested lists and dicts."""
    current = value
    for token in tokens:
        if isinstance(current, list):
            current = current[int(token)]
        else:
            current = current[token]
    return current
