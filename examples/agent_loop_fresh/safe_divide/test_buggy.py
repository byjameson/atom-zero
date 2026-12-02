from buggy import safe_divide


def test_division():
    assert safe_divide(6, 3) == 2
    assert safe_divide(1, 2) == 0.5


def test_zero_returns_none():
    assert safe_divide(1, 0) is None
