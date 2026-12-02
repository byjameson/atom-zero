from buggy import balanced_brackets


def test_balanced():
    assert balanced_brackets("([]{})") is True
    assert balanced_brackets("") is True


def test_wrong_nesting_and_counts():
    assert balanced_brackets("([)]") is False
    assert balanced_brackets("(]") is False
    assert balanced_brackets("(()") is False
