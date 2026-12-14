"""Replay helpers for the ring buffer."""


def tail(buffer, count):
    """Return the newest count items, oldest first."""
    items = buffer.to_list()
    if count <= 0:
        return []
    return items[-count:]
