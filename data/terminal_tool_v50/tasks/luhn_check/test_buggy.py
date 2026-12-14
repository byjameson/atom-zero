from buggy import luhn_check


def test_known_valid_card():
    assert luhn_check("79927398713") is True


def test_known_invalid_card():
    assert luhn_check("79927398710") is False


def test_zero_is_valid():
    assert luhn_check("0") is True


def test_long_valid_number():
    assert luhn_check("1234567812345670") is True


def test_letters_are_rejected():
    assert luhn_check("abc") is False


def test_empty_is_rejected():
    assert luhn_check("") is False
