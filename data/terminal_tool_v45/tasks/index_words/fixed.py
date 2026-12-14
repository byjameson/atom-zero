def index_words(text):
    """Map each word to the list of its zero-based positions in text."""
    positions = {}
    for index, word in enumerate(text.split()):
        if word not in positions:
            positions[word] = []
        positions[word].append(index)
    return positions
