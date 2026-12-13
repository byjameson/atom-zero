def is_sorted(items):
    """Return True when items are in non-decreasing order."""
    return items == sorted(items, reverse=True)
