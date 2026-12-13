from buggy import capitalize_first


def test_lowercase_word():
    assert capitalize_first("hello") == "Hello"


def test_keep_rest():
    assert capitalize_first("HELLO") == "HELLO"


def test_empty():
    assert capitalize_first("") == ""
