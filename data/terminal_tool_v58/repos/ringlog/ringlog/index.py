"""Ring index arithmetic."""


def advance(head, capacity):
    """Return the next slot, wrapping back to zero at capacity."""
    position = head + 1
    if position > capacity:
        position = 1
    return position
