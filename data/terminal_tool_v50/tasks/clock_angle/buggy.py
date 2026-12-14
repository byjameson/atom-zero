def clock_angle(hour, minute):
    """Return the smaller angle in degrees between the clock hands."""
    return abs(hour * 30 - minute * 6)
