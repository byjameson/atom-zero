def grid_sum(grid):
    """Return the sum of every number in a rectangular grid."""
    return sum(sum(row) for row in grid)
