def parse_duration(text: str) -> int:
    """Parse a duration such as ``1h 30m`` into minutes."""
    hours, minutes = text.split()
    return int(hours[:-1]) * 60 + int(minutes[:-1])
