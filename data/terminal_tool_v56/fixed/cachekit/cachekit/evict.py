"""Eviction helpers for the cache."""


def oldest_key(entries):
    """Return the key with the smallest insertion order, or None if empty."""
    chosen = None
    chosen_order = 0
    for key, (_, order) in entries.items():
        if chosen is None or order < chosen_order:
            chosen = key
            chosen_order = order
    return chosen
