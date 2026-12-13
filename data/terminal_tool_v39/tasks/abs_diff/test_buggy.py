from buggy import abs_diff


def test_larger_first():
    assert abs_diff(5, 3) == 2


def test_larger_second():
    assert abs_diff(3, 5) == 2


def test_equal():
    assert abs_diff(7, 7) == 0
