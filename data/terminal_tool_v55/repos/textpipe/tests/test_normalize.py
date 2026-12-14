from textpipe.normalize import collapse_spaces, normalize


def test_collapse_spaces_trims_repeated_whitespace():
    assert collapse_spaces("  a \n b\t ") == "a b"


def test_normalize_lowercases_every_word():
    assert normalize("Hello,   WORLD!") == "hello world"
