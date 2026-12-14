from gridworld.grid import Grid


def test_is_open_bounds_and_walls():
    grid = Grid(["..#", "..."])
    assert grid.is_open(0, 0) is True
    assert grid.is_open(0, 2) is False
    assert grid.is_open(-1, 0) is False
    assert grid.is_open(2, 0) is False


def test_find_marker():
    grid = Grid([".A.", "..."])
    assert grid.find("A") == (0, 1)
    assert grid.find("Z") is None
