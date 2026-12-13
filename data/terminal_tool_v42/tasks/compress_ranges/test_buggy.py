from buggy import compress_ranges


def test_mixed_runs():
    assert compress_ranges([1, 2, 3, 5]) == ["1-3", "5"]


def test_singletons():
    assert compress_ranges([1, 3, 5]) == ["1", "3", "5"]


def test_empty():
    assert compress_ranges([]) == []


def test_pair():
    assert compress_ranges([4, 5]) == ["4-5"]
