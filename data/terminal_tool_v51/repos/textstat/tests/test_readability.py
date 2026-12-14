from textstat.readability import (
    average_sentence_length,
    average_word_length,
    sentence_lengths,
)


def test_average_word_length():
    assert average_word_length("Hello, world!") == 5.0


def test_sentence_lengths():
    assert sentence_lengths("One two. Three four five.") == [2, 3]


def test_average_sentence_length():
    assert average_sentence_length("One two. Three four five.") == 2.5
