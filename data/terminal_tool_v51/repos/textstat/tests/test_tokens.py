from textstat.tokens import sentences, words


def test_words_are_lowercased_and_stripped():
    assert words("Hello, world! It's fine.") == ["hello", "world", "it's", "fine"]


def test_sentences_split_on_terminators():
    assert sentences("One two. Three! Four?") == ["One two", "Three", "Four"]
