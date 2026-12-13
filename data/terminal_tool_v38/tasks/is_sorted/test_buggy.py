from buggy import is_sorted


def test_sorted():
    assert is_sorted([1, 2, 2, 3]) is True


def test_descending():
    assert is_sorted([3, 2]) is False


def test_empty():
    assert is_sorted([]) is True
