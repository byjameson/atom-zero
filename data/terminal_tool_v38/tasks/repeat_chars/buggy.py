def repeat_chars(text, times):
    """Repeat each character times times."""
    return "".join(char * (times + 1) for char in text)
