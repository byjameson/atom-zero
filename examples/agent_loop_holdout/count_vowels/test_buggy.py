from buggy import count_vowels


def test_lowercase():
    assert count_vowels("hello") == 2


def test_uppercase():
    assert count_vowels("AEIOU") == 5
