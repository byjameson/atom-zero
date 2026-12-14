def spiral_order(grid):
    """Return grid values in clockwise spiral order from the top left."""
    if not grid:
        return []
    result = []
    rows, cols = len(grid), len(grid[0])
    top, bottom = 0, rows - 1
    left, right = 0, cols - 1
    while len(result) < rows * cols:
        for col in range(left, right + 1):
            result.append(grid[top][col])
        top += 1
        for row in range(top, bottom + 1):
            result.append(grid[row][right])
        right -= 1
        if top <= bottom:
            for col in range(right, left - 1, -1):
                result.append(grid[bottom][col])
            bottom -= 1
        if left <= right:
            for row in range(bottom, top - 1, -1):
                result.append(grid[row][left])
            left += 1
    return result
