from buggy import matrix_transpose


def test_rectangular():
    assert matrix_transpose([[1, 2], [3, 4], [5, 6]]) == [[1, 3, 5], [2, 4, 6]]


def test_square():
    assert matrix_transpose([[1, 2], [3, 4]]) == [[1, 3], [2, 4]]
