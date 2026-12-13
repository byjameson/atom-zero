from buggy import sum_squares


def test_positive():
    assert sum_squares([1, 2, 3]) == 14


def test_empty():
    assert sum_squares([]) == 0


def test_negative():
    assert sum_squares([-2, 3]) == 13
