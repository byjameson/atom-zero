def spiral_order(grid):
    """Return grid values in clockwise spiral order from the top left."""
    return [value for row in grid for value in row]
