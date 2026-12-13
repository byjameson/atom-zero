from buggy import max_of_three


def test_last_is_largest():
    assert max_of_three(1, 2, 3) == 3


def test_first_is_largest():
    assert max_of_three(9, 1, 2) == 9


def test_middle_is_largest():
    assert max_of_three(1, 9, 2) == 9
