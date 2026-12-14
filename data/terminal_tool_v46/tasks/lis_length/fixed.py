def lis_length(values):
    """Return the length of the longest strictly increasing subsequence."""
    if not values:
        return 0
    best = [1] * len(values)
    for index in range(1, len(values)):
        for earlier in range(index):
            if values[earlier] < values[index]:
                best[index] = max(best[index], best[earlier] + 1)
    return max(best)
