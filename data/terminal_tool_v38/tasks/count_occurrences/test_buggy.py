from buggy import count_occurrences


def test_repeated():
    assert count_occurrences("aaaa", "aa") == 2


def test_word():
    assert count_occurrences("banana", "na") == 2


def test_absent():
    assert count_occurrences("abc", "z") == 0
