def clamp01(value):
    """Clamp value to the inclusive range [0, 1]."""
    return min(max(value, 0), 1)
