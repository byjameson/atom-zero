def index_words(text):
    """Map each word to the list of its zero-based positions in text."""
    words = text.split()
    return {word: words.index(word) for word in words}
