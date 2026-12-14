from buggy import majority_element


def test_clear_majority():
    assert majority_element([2, 2, 1, 1, 1, 2, 2]) == 2


def test_no_majority_three_way():
    assert majority_element([1, 2, 3]) is None


def test_near_majority():
    assert majority_element([1, 1, 2, 3]) is None


def test_majority_at_end():
    assert majority_element([3, 3, 4, 4, 4]) == 4


def test_empty():
    assert majority_element([]) is None


def test_single():
    assert majority_element([5]) == 5
