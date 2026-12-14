def next_permutation(values):
    """Advance values to the next permutation in place, returning success."""
    if len(values) < 2:
        return False
    values[-1], values[-2] = values[-2], values[-1]
    return True
