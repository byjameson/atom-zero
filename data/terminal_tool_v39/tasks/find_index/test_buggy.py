from buggy import find_index


def test_present():
    assert find_index([10, 20, 30], 20) == 1


def test_absent():
    assert find_index(["a", "b"], "z") == -1


def test_empty():
    assert find_index([], 1) == -1
