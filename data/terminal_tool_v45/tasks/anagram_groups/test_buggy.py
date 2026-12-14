from buggy import anagram_groups


def test_three_groups():
    words = ["eat", "tea", "tan", "ate", "nat", "bat"]
    assert anagram_groups(words) == [["eat", "tea", "ate"], ["tan", "nat"], ["bat"]]


def test_single_word():
    assert anagram_groups(["abc"]) == [["abc"]]


def test_no_anagrams():
    assert anagram_groups(["a", "b"]) == [["a"], ["b"]]


def test_empty_input():
    assert anagram_groups([]) == []


def test_group_order_follows_first_seen():
    words = ["listen", "silent", "google", "enlist", "gooegl"]
    assert anagram_groups(words) == [["listen", "silent", "enlist"], ["google", "gooegl"]]
