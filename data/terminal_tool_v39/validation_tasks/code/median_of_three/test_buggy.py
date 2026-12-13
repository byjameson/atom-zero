from buggy import median_of_three


def test_distinct():
    assert median_of_three(3, 1, 2) == 2


def test_duplicate():
    assert median_of_three(5, 5, 1) == 5


def test_same():
    assert median_of_three(7, 7, 7) == 7
