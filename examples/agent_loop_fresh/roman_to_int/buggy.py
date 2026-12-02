def roman_to_int(text):
    """Convert a Roman numeral using I, V, X, L, C, D and M to an integer."""
    values = {"I": 1, "V": 5, "X": 10, "L": 50,
              "C": 100, "D": 500, "M": 1000}
    return sum(values[char] for char in text)
