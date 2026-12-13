from buggy import running_max


def test_peak():
    assert running_max([1, 3, 2]) == [1, 3, 3]


def test_descending():
    assert running_max([5, 4]) == [5, 5]


def test_empty():
    assert running_max([]) == []
