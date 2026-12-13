from buggy import min_max_diff


def test_spread():
    assert min_max_diff([1, 4, 9]) == 8


def test_flat():
    assert min_max_diff([5, 5]) == 0


def test_single():
    assert min_max_diff([3]) == 0
