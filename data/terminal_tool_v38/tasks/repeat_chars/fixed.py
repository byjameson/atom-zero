def repeat_chars(text, times):
    """Repeat each character times times."""
    return "".join(char * times for char in text)
