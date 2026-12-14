def expand_run_length(text):
    """Expand a run-length encoded string such as "a3b2c" into "aaabbc"."""
    letters = []
    for index in range(0, len(text), 2):
        letters.append(text[index] * int(text[index + 1]))
    return "".join(letters)
