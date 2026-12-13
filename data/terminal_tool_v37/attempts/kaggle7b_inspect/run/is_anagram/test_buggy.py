from buggy import is_anagram


def test_simple_anagram():
    assert is_anagram("listen", "silent") is True


def test_not_anagram():
    assert is_anagram("apple", "ample") is False


def test_case_insensitive():
    assert is_anagram("Tea", "Eat") is True
