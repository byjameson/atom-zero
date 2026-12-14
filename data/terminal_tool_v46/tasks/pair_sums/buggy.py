def pair_sums(values, target):
    """Count index pairs whose values add up to target."""
    return len([value for value in values if target - value in values]) // 2
