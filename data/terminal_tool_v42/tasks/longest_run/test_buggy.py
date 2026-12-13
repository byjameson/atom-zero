from buggy import longest_run


def test_mixed():
    assert longest_run([1, 1, 2, 2, 2, 3]) == 3


def test_all_distinct():
    assert longest_run([1, 2, 3]) == 1


def test_empty():
    assert longest_run([]) == 0
