def count_inversions(values):
    """Count pairs where an earlier value is greater than a later value."""
    return sum(1 for left, right in zip(values, values[1:]) if left > right)
