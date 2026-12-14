def count_paths(grid):
    """Count right/down paths from the top left to the bottom right.

    Cells holding 1 are blocked; 0 cells are free.
    """
    if not grid or not grid[0]:
        return 0
    rows = len(grid)
    cols = len(grid[0])
    ways = [[0] * cols for _ in range(rows)]
    for row in range(rows):
        for col in range(cols):
            if grid[row][col] == 1:
                continue
            if row == 0 and col == 0:
                ways[row][col] = 1
                continue
            above = ways[row - 1][col] if row > 0 else 0
            left = ways[row][col - 1] if col > 0 else 0
            ways[row][col] = above + left
    return ways[rows - 1][cols - 1]
