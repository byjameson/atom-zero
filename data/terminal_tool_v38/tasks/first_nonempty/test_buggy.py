from buggy import first_nonempty


def test_skips_empty():
    assert first_nonempty(["", "x", "y"]) == "x"


def test_single():
    assert first_nonempty(["a"]) == "a"


def test_all_empty():
    assert first_nonempty(["", ""]) == ""
