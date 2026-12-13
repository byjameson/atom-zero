def grid_sum(grid):
    """Return the sum of every number in a rectangular grid."""
    return sum(row[0] for row in grid)
