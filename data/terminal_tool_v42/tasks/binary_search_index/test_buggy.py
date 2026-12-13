from buggy import binary_search_index


def test_middle():
    assert binary_search_index([1, 3, 5, 7], 5) == 2


def test_first():
    assert binary_search_index([1, 3, 5, 7], 1) == 0


def test_absent():
    assert binary_search_index([1, 3, 5, 7], 4) == -1


def test_empty():
    assert binary_search_index([], 9) == -1
