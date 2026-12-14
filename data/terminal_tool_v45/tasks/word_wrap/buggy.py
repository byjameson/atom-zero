def word_wrap(text, width):
    """Wrap text into lines of at most width characters, splitting on spaces."""
    words = text.split()
    return [" ".join(words[index:index + width]) for index in range(0, len(words), width)]
