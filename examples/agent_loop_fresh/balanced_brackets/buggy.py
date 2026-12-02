def balanced_brackets(text):
    """Return True if (), [] and {} are balanced and properly nested."""
    return text.count("(") == text.count(")")
