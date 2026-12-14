"""Maze map loaded from a list of strings."""

WALL = "#"


class Maze:
    """A rectangular maze; '#' is a wall and every other cell is open."""

    def __init__(self, rows):
        self.rows = [list(row) for row in rows]
        self.height = len(self.rows)
        self.width = len(self.rows[0]) if self.rows else 0

    def is_open(self, row, col):
        """Return True when (row, col) is inside the maze and not a wall."""
        if not 0 <= row < self.height:
            return False
        if not 0 <= col < self.width:
            return False
        return self.rows[row][col] != WALL

    def find(self, marker):
        """Return the first (row, col) holding marker, or None."""
        for row_index, row in enumerate(self.rows):
            for col_index, cell in enumerate(row):
                if cell == marker:
                    return row_index, col_index
        return None
