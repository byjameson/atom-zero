from buggy import sum_even


def test_mixed():
    assert sum_even([1, 2, 3, 4]) == 6


def test_odd_only():
    assert sum_even([1, 3]) == 0


def test_empty():
    assert sum_even([]) == 0
