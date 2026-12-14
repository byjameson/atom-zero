"""Shortest-path search over a Grid."""


def shortest_path(grid, start, goal):
    """Return the fewest steps from start to goal, or None if unreachable."""
    if start == goal:
        return 0
    queue = [start]
    distance = {start: 0}
    while queue:
        row, col = queue.pop(0)
        for delta_row, delta_col in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            next_row = row + delta_row
            next_col = col + delta_col
            if not grid.is_open(next_row, next_col):
                continue
            cell = (next_row, next_col)
            if cell in distance:
                continue
            distance[cell] = distance[(row, col)] + 1
            if cell == goal:
                return distance[cell]
            queue.append(cell)
    return None
