"""Greedy interval scheduling."""


def max_non_overlapping(intervals):
    """Return the maximum number of mutually non-overlapping intervals."""
    ordered = sorted(intervals, key=lambda pair: pair[1])
    count = 0
    last_end = None
    for start, end in ordered:
        if last_end is None or start >= last_end:
            count += 1
            last_end = end
    return count
