from buggy import rain_water


def test_classic_profile():
    heights = [0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]
    assert rain_water(heights) == 6


def test_two_pools():
    assert rain_water([4, 2, 0, 3, 2, 5]) == 9


def test_empty_profile():
    assert rain_water([]) == 0


def test_strictly_rising():
    assert rain_water([1, 2, 3]) == 0


def test_single_pool():
    assert rain_water([3, 0, 3]) == 3
