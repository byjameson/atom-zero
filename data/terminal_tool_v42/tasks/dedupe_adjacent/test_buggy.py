from buggy import dedupe_adjacent


def test_runs():
    assert dedupe_adjacent([1, 1, 2, 2, 1]) == [1, 2, 1]


def test_repeated_later():
    assert dedupe_adjacent([1, 2, 1]) == [1, 2, 1]


def test_empty():
    assert dedupe_adjacent([]) == []
