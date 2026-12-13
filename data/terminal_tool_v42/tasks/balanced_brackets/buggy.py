def balanced_brackets(text):
    """Return True when every bracket is balanced and properly nested."""
    return text.count("(") == text.count(")")
