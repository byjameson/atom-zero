from gridworld.grid import Grid
from gridworld.search import shortest_path


def test_open_grid():
    grid = Grid(["...", "...", "..."])
    assert shortest_path(grid, (0, 0), (2, 2)) == 4


def test_detour_around_wall():
    grid = Grid([".#.", "...", "..."])
    assert shortest_path(grid, (0, 0), (0, 2)) == 4


def test_long_detour_around_wall():
    grid = Grid([".#..", ".#..", "...."])
    assert shortest_path(grid, (0, 0), (0, 2)) == 6


def test_unreachable_goal():
    grid = Grid(["...", "###", "..."])
    assert shortest_path(grid, (0, 0), (2, 0)) is None
