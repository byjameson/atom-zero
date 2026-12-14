"""Neighbour counting and dead-end detection for a Maze."""

DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def open_neighbors(maze, row, col):
    """Return how many orthogonal neighbours of (row, col) are open."""
    count = 0
    for delta_row, delta_col in DIRECTIONS:
        next_row = row + delta_row
        next_col = col + delta_col
        if not 0 <= next_row < maze.height:
            continue
        if not 0 <= next_col < maze.width:
            continue
        if maze.rows[next_row][next_col] == "#":
            continue
        count += 1
    return count


def dead_end_count(maze):
    """Count open cells with exactly one open orthogonal neighbour."""
    total = 0
    for row in range(maze.height):
        for col in range(maze.width):
            if maze.is_open(row, col) and open_neighbors(maze, row, col) == 1:
                total += 1
    return total
