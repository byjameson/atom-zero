from buggy import last_word


def test_three_words():
    assert last_word("alpha beta gamma") == "gamma"


def test_single():
    assert last_word("solo") == "solo"


def test_extra_spaces():
    assert last_word("  a  b  ") == "b"
