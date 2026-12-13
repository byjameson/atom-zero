def ends_with_any(text, suffixes):
    """Return True when text ends with any suffix."""
    return any(text.endswith(suffix) for suffix in suffixes)
