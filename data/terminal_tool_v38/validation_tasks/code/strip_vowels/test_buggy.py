from buggy import strip_vowels


def test_word():
    assert strip_vowels("banana") == "bnn"


def test_uppercase():
    assert strip_vowels("AEIOU") == ""


def test_no_vowels():
    assert strip_vowels("xyz") == "xyz"
