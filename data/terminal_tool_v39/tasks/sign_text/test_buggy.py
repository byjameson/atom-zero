from buggy import sign_text


def test_positive():
    assert sign_text(5) == "positive"


def test_negative():
    assert sign_text(-2) == "negative"


def test_zero():
    assert sign_text(0) == "zero"
