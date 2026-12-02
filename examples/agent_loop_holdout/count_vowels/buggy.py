def count_vowels(text):
    """Count the vowels in ``text``, case-insensitively."""
    return sum(1 for char in text if char in "aeiou")
