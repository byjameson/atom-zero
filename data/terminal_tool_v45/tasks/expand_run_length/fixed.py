def expand_run_length(text):
    """Expand a run-length encoded string such as "a3b2c" into "aaabbc"."""
    letters = []
    index = 0
    while index < len(text):
        char = text[index]
        index += 1
        digits = ""
        while index < len(text) and text[index].isdigit():
            digits += text[index]
            index += 1
        if digits == "":
            letters.append(char)
        else:
            letters.append(char * int(digits))
    return "".join(letters)
