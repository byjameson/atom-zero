"""Small interval summaries."""


def busy_minutes(intervals):
    """Return the total number of minutes covered by the intervals."""
    return sum(end - start for start, end in intervals)
