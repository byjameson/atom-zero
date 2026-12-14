from matrixkit.ops import matmul, shape, transpose


def test_shape_of_rectangular_matrix():
    assert shape([[1, 2, 3], [4, 5, 6]]) == (2, 3)


def test_transpose_swaps_rows_and_columns():
    assert transpose([[1, 2, 3], [4, 5, 6]]) == [[1, 4], [2, 5], [3, 6]]


def test_matmul_multiplies_rectangular_matrices():
    left = [[1, 2, 3], [4, 5, 6]]
    right = [[7, 8], [9, 10], [11, 12]]
    assert matmul(left, right) == [[58, 64], [139, 154]]


def test_matmul_with_identity_matrix():
    left = [[1, 2], [3, 4]]
    identity = [[1, 0], [0, 1]]
    assert matmul(left, identity) == [[1, 2], [3, 4]]
