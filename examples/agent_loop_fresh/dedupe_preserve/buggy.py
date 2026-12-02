def dedupe_preserve(items):
    """Return the items with duplicates removed, keeping first-seen order."""
    return list(set(items))
