from buggy import repeat_chars


def test_twice():
    assert repeat_chars("ab", 2) == "aabb"


def test_zero():
    assert repeat_chars("x", 0) == ""


def test_once():
    assert repeat_chars("hi", 1) == "hi"
