def pairwise_diff(values):
    """Return b - a for each adjacent pair (a, b)."""
    return [b - a for a, b in zip(values, values[1:])]
