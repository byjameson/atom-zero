from buggy import merge_sorted


def test_interleaved():
    assert merge_sorted([1, 4], [2, 3]) == [1, 2, 3, 4]


def test_empty_left():
    assert merge_sorted([], [1]) == [1]


def test_empty_right():
    assert merge_sorted([1, 2], []) == [1, 2]
