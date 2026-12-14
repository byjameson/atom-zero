from buggy import next_greater


def test_valley():
    assert next_greater([2, 1, 3]) == [3, 3, -1]


def test_mixed_order():
    assert next_greater([1, 3, 2, 4]) == [3, 4, 4, -1]


def test_decreasing():
    assert next_greater([5, 4, 3]) == [-1, -1, -1]


def test_single_value():
    assert next_greater([7]) == [-1]


def test_increasing():
    assert next_greater([1, 2, 3, 4]) == [2, 3, 4, -1]
