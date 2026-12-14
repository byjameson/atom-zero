from buggy import next_permutation


def test_ascending():
    values = [1, 2, 3]
    assert next_permutation(values) is True
    assert values == [1, 3, 2]


def test_descending_wraps_around():
    values = [3, 2, 1]
    assert next_permutation(values) is False
    assert values == [1, 2, 3]


def test_duplicates():
    values = [1, 1, 3]
    assert next_permutation(values) is True
    assert values == [1, 3, 1]


def test_pivot_in_middle():
    values = [1, 3, 2]
    assert next_permutation(values) is True
    assert values == [2, 1, 3]


def test_repeated_tail():
    values = [2, 1, 2]
    assert next_permutation(values) is True
    assert values == [2, 2, 1]


def test_close_values():
    values = [1, 5, 1]
    assert next_permutation(values) is True
    assert values == [5, 1, 1]


def test_empty():
    values = []
    assert next_permutation(values) is False
    assert values == []


def test_single_value():
    values = [1]
    assert next_permutation(values) is False
    assert values == [1]
