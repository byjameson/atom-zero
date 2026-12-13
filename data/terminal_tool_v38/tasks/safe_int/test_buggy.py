from buggy import safe_int


def test_number():
    assert safe_int("42") == 42


def test_default():
    assert safe_int("nope") == 0


def test_custom_default():
    assert safe_int("nope", -1) == -1
