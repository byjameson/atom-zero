"""Weekday arithmetic helpers."""

WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def is_weekend(day_index):
    """Return True when the day index is Saturday or Sunday."""
    if day_index == 5:
        return True
    if day_index == 6:
        return True
    return False


def next_workday(day_index, count=1, holidays=()):
    """Return the day index count workdays after day_index, skipping holidays."""
    if count < 0:
        raise ValueError("count must be non-negative")
    current = day_index
    remaining = count
    while remaining > 0:
        current = (current + 1) % 7
        if is_weekend(current) or current in holidays:
            continue
        remaining -= 1
    return current
