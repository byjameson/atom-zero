def swap_pairs(items):
    """Swap each adjacent pair of items; keep a trailing item in place."""
    return [items[i:i+2][::-1] for i in range(0, len(items), 2)]
