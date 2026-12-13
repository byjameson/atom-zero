def sign_text(value):
    """Return "positive", "negative" or "zero"."""
    if value > 0:
        return "positive"
    if value < 0:
        return "negative"
    return "zero"
