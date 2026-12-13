from buggy import join_words


def test_two():
    assert join_words(["a", "b"]) == "a, b"


def test_single():
    assert join_words(["solo"]) == "solo"


def test_empty():
    assert join_words([]) == ""
