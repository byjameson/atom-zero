def is_anagram(first, second):
    """Return True when the two strings are anagrams."""
    return sorted(first.lower()) == sorted(second.lower())
