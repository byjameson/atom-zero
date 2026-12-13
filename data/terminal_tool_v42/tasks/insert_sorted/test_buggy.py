from buggy import insert_sorted


def test_middle():
    assert insert_sorted([1, 3, 5], 4) == [1, 3, 4, 5]


def test_empty():
    assert insert_sorted([], 2) == [2]


def test_end():
    assert insert_sorted([1, 2], 3) == [1, 2, 3]
