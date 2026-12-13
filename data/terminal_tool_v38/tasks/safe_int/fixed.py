def safe_int(text, default=0):
    """Parse an integer, returning default on failure."""
    try:
        return int(text)
    except (TypeError, ValueError):
        return default
