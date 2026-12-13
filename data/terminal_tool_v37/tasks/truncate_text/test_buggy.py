from buggy import truncate_text


def test_short_text_unchanged():
    assert truncate_text("abc", 5) == "abc"


def test_exact_length_unchanged():
    assert truncate_text("abcde", 5) == "abcde"


def test_long_text_cut():
    assert truncate_text("abcdef", 3) == "abc..."
