from buggy import dedupe_preserve


def test_keeps_first_order():
    assert dedupe_preserve([3, 1, 3, 2, 1]) == [3, 1, 2]


def test_empty_and_unique():
    assert dedupe_preserve([]) == []
    assert dedupe_preserve(["a", "b"]) == ["a", "b"]
