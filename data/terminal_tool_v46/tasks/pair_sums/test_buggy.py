from buggy import pair_sums


def test_three_equal_ones():
    assert pair_sums([1, 1, 1], 2) == 3


def test_four_zeros():
    assert pair_sums([0, 0, 0, 0], 0) == 6


def test_distinct_pairs():
    assert pair_sums([1, 2, 3, 4], 5) == 2


def test_single_pair():
    assert pair_sums([1, 2], 3) == 1


def test_empty():
    assert pair_sums([], 5) == 0


def test_three_twos():
    assert pair_sums([2, 2, 2], 4) == 3
