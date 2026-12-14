from buggy import index_words


def test_repeated_words():
    assert index_words("a b a c b") == {"a": [0, 2], "b": [1, 4], "c": [3]}


def test_all_unique():
    assert index_words("x y z") == {"x": [0], "y": [1], "z": [2]}


def test_empty_text():
    assert index_words("") == {}


def test_single_repeated_word():
    assert index_words("go go go") == {"go": [0, 1, 2]}
