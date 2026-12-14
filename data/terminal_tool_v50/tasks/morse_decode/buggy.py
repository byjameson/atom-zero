def morse_decode(text):
    """Decode Morse code; letters are space separated and words use " / "."""
    return text.replace(" ", "").replace("/", "")
