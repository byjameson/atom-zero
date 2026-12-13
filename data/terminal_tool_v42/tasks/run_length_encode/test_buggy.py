from buggy import run_length_encode


def test_runs():
    assert run_length_encode("aab") == [("a", 2), ("b", 1)]


def test_singletons():
    assert run_length_encode("abc") == [("a", 1), ("b", 1), ("c", 1)]


def test_empty():
    assert run_length_encode("") == []
