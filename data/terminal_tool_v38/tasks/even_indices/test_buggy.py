from buggy import even_indices


def test_numbers():
    assert even_indices([10, 20, 30, 40, 50]) == [10, 30, 50]


def test_letters():
    assert even_indices(["a", "b", "c", "d"]) == ["a", "c"]


def test_empty():
    assert even_indices([]) == []
