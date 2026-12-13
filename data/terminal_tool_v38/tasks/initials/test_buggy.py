from buggy import initials


def test_two_words():
    assert initials("ada lovelace") == "A.L."


def test_three_words():
    assert initials("grace brewster hopper") == "G.B.H."


def test_empty():
    assert initials("") == ""
