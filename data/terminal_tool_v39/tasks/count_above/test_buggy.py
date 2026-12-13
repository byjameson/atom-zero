from buggy import count_above


def test_mixed():
    assert count_above([1, 2, 3], 2) == 1


def test_boundary():
    assert count_above([3, 3], 3) == 0


def test_empty():
    assert count_above([], 0) == 0
