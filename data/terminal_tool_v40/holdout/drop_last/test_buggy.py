from buggy import drop_last


def test_three():
    assert drop_last([1, 2, 3]) == [1, 2]


def test_single():
    assert drop_last([1]) == []


def test_empty():
    assert drop_last([]) == []
