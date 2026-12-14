"""Greedy interval scheduling."""


def max_non_overlapping(intervals):
    """Return the maximum number of mutually non-overlapping intervals."""
    ordered = sorted(intervals, key=lambda pair: pair[0])
    count = 0
    previous_start = -1
    for start, end in ordered:
        if start >= previous_start + 1:
            count += 1
            previous_start = start
    return count
