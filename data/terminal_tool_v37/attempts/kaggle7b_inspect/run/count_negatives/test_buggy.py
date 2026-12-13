from buggy import count_negatives


def test_mixed():
    assert count_negatives([1, -2, 3, -4]) == 2


def test_zero_is_not_negative():
    assert count_negatives([0, 5]) == 0


def test_all_negative():
    assert count_negatives([-1, -2, -3]) == 3
