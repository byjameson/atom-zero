from buggy import balanced_brackets


def test_all_pairs():
    assert balanced_brackets("()[]{}") is True


def test_unmatched():
    assert balanced_brackets("(]") is False


def test_wrong_order():
    assert balanced_brackets("([)]") is False


def test_no_brackets():
    assert balanced_brackets("plain text") is True
