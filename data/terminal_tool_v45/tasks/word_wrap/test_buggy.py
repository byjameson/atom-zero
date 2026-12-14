from buggy import word_wrap


def test_splits_on_width_not_word_count():
    assert word_wrap("the quick brown fox jumps", 10) == ["the quick", "brown fox", "jumps"]


def test_short_width():
    assert word_wrap("a b c d", 3) == ["a b", "c d"]


def test_everything_fits():
    assert word_wrap("hello world", 11) == ["hello world"]


def test_empty_text():
    assert word_wrap("", 5) == []


def test_even_split():
    assert word_wrap("one two three four", 7) == ["one two", "three", "four"]
