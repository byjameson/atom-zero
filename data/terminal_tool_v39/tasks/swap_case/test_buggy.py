from buggy import swap_case


def test_mixed():
    assert swap_case("AbC") == "aBc"


def test_lower():
    assert swap_case("hello") == "HELLO"


def test_digits():
    assert swap_case("123") == "123"
