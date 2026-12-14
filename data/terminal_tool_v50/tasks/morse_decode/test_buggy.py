import pytest

from buggy import morse_decode


def test_sos():
    assert morse_decode("... --- ...") == "SOS"


def test_two_words():
    text = ".... . .-.. .-.. --- / .-- --- .-. .-.. -.."
    assert morse_decode(text) == "HELLO WORLD"


def test_empty_text():
    assert morse_decode("") == ""


def test_short_words():
    assert morse_decode(".- / -...") == "A B"


def test_unknown_code_rejected():
    with pytest.raises(ValueError):
        morse_decode(".--.-")
