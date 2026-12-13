from buggy import flatten_nested


def test_deep():
    assert flatten_nested([1, [2, [3]], 4]) == [1, 2, 3, 4]


def test_empty():
    assert flatten_nested([]) == []


def test_shallow():
    assert flatten_nested([[1, 2], [3]]) == [1, 2, 3]
