from buggy import run_length_encode


def test_runs():
    assert run_length_encode("aaabb") == "a3b2"
    assert run_length_encode("abc") == "a1b1c1"


def test_empty():
    assert run_length_encode("") == ""
