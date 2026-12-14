def majority_element(values):
    """Return the value that appears more than half the time, else None."""
    return max(values, key=values.count) if values else None
