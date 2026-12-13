from buggy import grid_sum


def test_two_rows():
    assert grid_sum([[1, 2], [3, 4]]) == 10


def test_empty():
    assert grid_sum([]) == 0


def test_single():
    assert grid_sum([[5]]) == 5
