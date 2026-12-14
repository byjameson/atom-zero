"""Simple readability statistics built on the token helpers."""

from textstat.tokens import sentences, words


def average_word_length(text):
    """Return the mean number of letters per word, or 0.0 without words."""
    word_list = words(text)
    if not word_list:
        return 0.0
    return sum(len(word) for word in word_list) / len(word_list)


def sentence_lengths(text):
    """Return the number of words in each non-empty sentence."""
    lengths = []
    total = 0
    for sentence in sentences(text):
        total += len(words(sentence))
        lengths.append(total)
    return lengths


def average_sentence_length(text):
    """Return the mean words per sentence, or 0.0 without sentences."""
    lengths = sentence_lengths(text)
    if not lengths:
        return 0.0
    return sum(lengths) / len(lengths)
