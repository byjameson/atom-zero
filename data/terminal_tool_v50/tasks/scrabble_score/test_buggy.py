from buggy import scrabble_score


def test_cabbage():
    assert scrabble_score("cabbage") == 14


def test_mixed_case_q():
    assert scrabble_score("Quiz") == 22


def test_empty_word():
    assert scrabble_score("") == 0


def test_ignores_punctuation():
    assert scrabble_score("!!!") == 0


def test_phrase_with_punctuation():
    assert scrabble_score("Hello, World!") == 17
