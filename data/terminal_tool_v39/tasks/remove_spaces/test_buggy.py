from buggy import remove_spaces


def test_internal():
    assert remove_spaces("a b c") == "abc"


def test_edges():
    assert remove_spaces(" a ") == "a"


def test_none():
    assert remove_spaces("ab") == "ab"
