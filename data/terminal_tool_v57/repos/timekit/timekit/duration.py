"""Duration formatting."""


def format_duration(seconds):
    """Format seconds as '1h 2m 3s', omitting zero leading units."""
    if seconds < 0:
        raise ValueError("seconds must be non-negative")
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    parts = []
    if hours:
        parts.append(str(hours) + "h")
    if minutes:
        parts.append(str(minutes) + "m")
    if secs or not parts:
        parts.append(str(secs) + "s")
    return " ".join(parts)
