def anagram_groups(words):
    """Group words that are anagrams, keeping first appearance order."""
    return [[word for word in words if sorted(word) == sorted(words[0])]]
