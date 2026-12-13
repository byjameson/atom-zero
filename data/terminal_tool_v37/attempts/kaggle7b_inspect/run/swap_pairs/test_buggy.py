from buggy import swap_pairs


def test_even_length():
    assert swap_pairs([1, 2, 3, 4]) == [2, 1, 4, 3]


def test_odd_length():
    assert swap_pairs([1, 2, 3]) == [2, 1, 3]


def test_empty():
    assert swap_pairs([]) == []
