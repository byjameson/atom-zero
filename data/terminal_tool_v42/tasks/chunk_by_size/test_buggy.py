from buggy import chunk_by_size


def test_remainder():
    assert chunk_by_size([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]


def test_empty():
    assert chunk_by_size([], 2) == []


def test_large_chunk():
    assert chunk_by_size([1, 2], 5) == [[1, 2]]
