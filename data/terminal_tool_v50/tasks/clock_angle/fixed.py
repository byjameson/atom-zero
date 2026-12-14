def clock_angle(hour, minute):
    """Return the smaller angle in degrees between the clock hands."""
    if not 0 <= hour < 24 or not 0 <= minute < 60:
        raise ValueError("invalid time")
    hour_angle = (hour % 12) * 30 + minute * 0.5
    minute_angle = minute * 6
    difference = abs(hour_angle - minute_angle)
    return min(difference, 360 - difference)
