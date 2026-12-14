"""Parsing and ordering of minute intervals."""


def parse_interval(text):
    """Parse 'HH:MM-HH:MM' into a (start, end) minute pair."""
    start_text, end_text = text.split("-")
    start_hour, start_minute = start_text.split(":")
    end_hour, end_minute = end_text.split(":")
    start = int(start_hour) * 60 + int(start_minute)
    end = int(end_hour) * 60 + int(end_minute)
    if end <= start:
        raise ValueError("end must be after start")
    return start, end


def sort_by_start(intervals):
    """Return intervals sorted by start time."""
    return sorted(intervals, key=lambda pair: pair[0])
