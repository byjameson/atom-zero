from buggy import longest_common_prefix


def test_three_words():
    assert longest_common_prefix(["flower", "flow", "flight"]) == "fl"


def test_none_shared():
    assert longest_common_prefix(["dog", "car"]) == ""


def test_single_word():
    assert longest_common_prefix(["same"]) == "same"
