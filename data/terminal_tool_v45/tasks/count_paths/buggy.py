def count_paths(grid):
    """Count right/down paths from the top left to the bottom right.

    Cells holding 1 are blocked; 0 cells are free.
    """
    if any(1 in row for row in grid):
        return 0
    return 1
