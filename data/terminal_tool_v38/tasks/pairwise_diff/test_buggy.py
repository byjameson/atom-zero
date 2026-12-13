from buggy import pairwise_diff


def test_rising():
    assert pairwise_diff([1, 4, 9]) == [3, 5]


def test_falling():
    assert pairwise_diff([5, 3, 1]) == [-2, -2]


def test_single():
    assert pairwise_diff([7]) == []
