from buggy import spiral_order


def test_three_by_three():
    grid = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
    assert spiral_order(grid) == [1, 2, 3, 6, 9, 8, 7, 4, 5]


def test_two_by_two():
    assert spiral_order([[1, 2], [3, 4]]) == [1, 2, 4, 3]


def test_single_cell():
    assert spiral_order([[1]]) == [1]


def test_empty_grid():
    assert spiral_order([]) == []


def test_wide_grid():
    grid = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]
    assert spiral_order(grid) == [1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7]


def test_tall_grid():
    assert spiral_order([[1], [2], [3]]) == [1, 2, 3]
