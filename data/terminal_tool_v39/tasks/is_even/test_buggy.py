from buggy import is_even


def test_four():
    assert is_even(4) is True


def test_three():
    assert is_even(3) is False


def test_zero():
    assert is_even(0) is True
