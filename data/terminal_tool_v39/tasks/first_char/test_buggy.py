from buggy import first_char


def test_word():
    assert first_char("abc") == "a"


def test_empty():
    assert first_char("") == ""


def test_single():
    assert first_char("Z") == "Z"
