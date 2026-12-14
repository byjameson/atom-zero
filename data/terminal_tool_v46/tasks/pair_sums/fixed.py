def pair_sums(values, target):
    """Count index pairs whose values add up to target."""
    seen = {}
    total = 0
    for value in values:
        total += seen.get(target - value, 0)
        seen[value] = seen.get(value, 0) + 1
    return total
