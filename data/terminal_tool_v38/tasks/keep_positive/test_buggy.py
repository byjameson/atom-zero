from buggy import keep_positive


def test_mixed():
    assert keep_positive([-1, 0, 2]) == [2]


def test_zero_only():
    assert keep_positive([0]) == []


def test_positive_only():
    assert keep_positive([1, 2]) == [1, 2]
