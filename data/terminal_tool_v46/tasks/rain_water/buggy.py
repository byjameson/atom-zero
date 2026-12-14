def rain_water(heights):
    """Return how much water is trapped between the bars."""
    return max(heights, default=0) - min(heights, default=0)
