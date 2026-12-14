from buggy import column_sums


def test_square_grid():
    assert column_sums([[1, 2, 3], [4, 5, 6]]) == [5, 7, 9]


def test_ragged_grid():
    assert column_sums([[1], [2, 3], [4, 5, 6]]) == [7, 8, 6]


def test_empty_grid():
    assert column_sums([]) == []


def test_zero_grid():
    assert column_sums([[0, 0], [0, 0]]) == [0, 0]


def test_mixed_widths():
    assert column_sums([[5, 5], [1], [9, 1, 1]]) == [15, 6, 1]
