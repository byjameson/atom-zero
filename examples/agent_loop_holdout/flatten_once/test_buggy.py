from buggy import flatten_once


def test_flattens_lists():
    assert flatten_once([[1, 2], [3], 4]) == [1, 2, 3, 4]


def test_empty():
    assert flatten_once([]) == []
