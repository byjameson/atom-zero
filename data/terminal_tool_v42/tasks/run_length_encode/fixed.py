def run_length_encode(text):
    """Encode runs as character/count pairs."""
    if not text:
        return []
    encoded = []
    current = text[0]
    count = 1
    for char in text[1:]:
        if char == current:
            count += 1
            continue
        encoded.append((current, count))
        current = char
        count = 1
    encoded.append((current, count))
    return encoded
