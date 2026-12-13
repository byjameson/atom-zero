from buggy import mean_ints


def test_even_mean():
    assert mean_ints([1, 2, 3]) == 2.0


def test_fractional_mean():
    assert mean_ints([1, 2]) == 1.5


def test_empty():
    assert mean_ints([]) == 0.0
