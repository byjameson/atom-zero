def strip_vowels(text):
    """Return text with every ASCII vowel removed."""
    return "".join(char for char in text
                   if char.lower() not in "aeiou")
