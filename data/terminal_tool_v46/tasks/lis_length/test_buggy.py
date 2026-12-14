from buggy import lis_length


def test_classic():
    assert lis_length([10, 9, 2, 5, 3, 7, 101, 18]) == 4


def test_strictly_rising():
    assert lis_length([1, 2, 3, 4]) == 4


def test_all_equal():
    assert lis_length([5, 5, 5]) == 1


def test_empty():
    assert lis_length([]) == 0


def test_short_mix():
    assert lis_length([3, 1, 2]) == 2


def test_alternating():
    assert lis_length([1, 3, 2, 4, 3, 5]) == 4
