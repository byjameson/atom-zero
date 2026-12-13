from buggy import double_values


def test_positive():
    assert double_values([1, 2, 3]) == [2, 4, 6]


def test_zero():
    assert double_values([0]) == [0]


def test_negative():
    assert double_values([-1]) == [-2]
