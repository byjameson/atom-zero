from mazelib.maze import Maze


def test_is_open_respects_walls_and_bounds():
    maze = Maze(["..#", "..."])
    assert maze.is_open(0, 0) is True
    assert maze.is_open(0, 2) is False
    assert maze.is_open(-1, 0) is False
    assert maze.is_open(2, 0) is False


def test_find_returns_first_marker():
    maze = Maze([".S.", "..."])
    assert maze.find("S") == (0, 1)
    assert maze.find("X") is None
