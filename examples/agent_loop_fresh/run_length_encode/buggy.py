def run_length_encode(text):
    """Encode runs as character plus count, e.g. ``aaabb`` -> ``a3b2``."""
    return "".join(f"{char}{text.count(char)}" for char in text)
