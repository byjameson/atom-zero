def truncate_text(text, limit):
    """Shorten text to limit characters, adding "..." when cut."""
    if len(text) <= limit:
        return text
    return text[:limit] + "..."
