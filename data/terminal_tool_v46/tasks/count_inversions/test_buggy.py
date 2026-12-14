from buggy import count_inversions


def test_mixed():
    assert count_inversions([2, 4, 1, 3, 5]) == 3


def test_reversed():
    assert count_inversions([5, 4, 3, 2, 1]) == 10


def test_sorted():
    assert count_inversions([1, 2, 3]) == 0


def test_empty():
    assert count_inversions([]) == 0


def test_duplicates():
    assert count_inversions([2, 1, 2, 1]) == 3


def test_one_swap():
    assert count_inversions([1, 3, 2]) == 1
