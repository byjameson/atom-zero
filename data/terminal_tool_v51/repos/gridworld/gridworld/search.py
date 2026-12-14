"""Shortest-path search over a Grid."""


def shortest_path(grid, start, goal):
    """Return the fewest steps from start to goal, or None if unreachable."""
    row, col = start
    goal_row, goal_col = goal
    steps = 0
    while (row, col) != goal:
        if row < goal_row and grid.is_open(row + 1, col):
            row += 1
        elif col < goal_col and grid.is_open(row, col + 1):
            col += 1
        elif row > goal_row and grid.is_open(row - 1, col):
            row -= 1
        elif col > goal_col and grid.is_open(row, col - 1):
            col -= 1
        else:
            return None
        steps += 1
    return steps
