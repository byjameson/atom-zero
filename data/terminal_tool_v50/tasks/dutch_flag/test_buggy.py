from buggy import dutch_flag


def test_mixed_values():
    values = [2, 0, 2, 1, 1, 0]
    assert dutch_flag(values, 1) == (2, 2)
    assert values == [0, 0, 1, 1, 2, 2]


def test_three_distinct():
    values = [3, 1, 2]
    assert dutch_flag(values, 2) == (1, 1)
    assert values == [1, 2, 3]


def test_all_equal():
    values = [4, 4]
    assert dutch_flag(values, 4) == (0, 2)
    assert values == [4, 4]


def test_all_less():
    values = [1, 2]
    assert dutch_flag(values, 5) == (2, 0)
    assert values == [1, 2]


def test_empty():
    values = []
    assert dutch_flag(values, 3) == (0, 0)
    assert values == []


def test_reverse_sorted():
    values = [5, 4, 3]
    assert dutch_flag(values, 4) == (1, 1)
    assert values == [3, 4, 5]
