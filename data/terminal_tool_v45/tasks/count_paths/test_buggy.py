from buggy import count_paths


def test_two_by_two_open():
    assert count_paths([[0, 0], [0, 0]]) == 2


def test_two_by_three_open():
    assert count_paths([[0, 0, 0], [0, 0, 0]]) == 3


def test_end_blocked():
    assert count_paths([[0, 0], [0, 1]]) == 0


def test_block_in_first_row_forces_turn():
    assert count_paths([[0, 1], [0, 0]]) == 1


def test_center_blocked():
    grid = [[0, 0, 0], [0, 1, 0], [0, 0, 0]]
    assert count_paths(grid) == 2


def test_single_cell():
    assert count_paths([[0]]) == 1
