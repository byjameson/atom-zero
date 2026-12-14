def morse_decode(text):
    """Decode Morse code; letters are space separated and words use " / "."""
    table = {
        ".-": "A", "-...": "B", "-.-.": "C", "-..": "D", ".": "E",
        "..-.": "F", "--.": "G", "....": "H", "..": "I", ".---": "J",
        "-.-": "K", ".-..": "L", "--": "M", "-.": "N", "---": "O",
        ".--.": "P", "--.-": "Q", ".-.": "R", "...": "S", "-": "T",
        "..-": "U", "...-": "V", ".--": "W", "-..-": "X", "-.--": "Y",
        "--..": "Z",
    }
    words = []
    for word in text.split(" / "):
        letters = []
        for code in word.split():
            if code not in table:
                raise ValueError("unknown code: " + code)
            letters.append(table[code])
        words.append("".join(letters))
    return " ".join(words)
