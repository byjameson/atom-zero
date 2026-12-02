from buggy import normalize_whitespace


def test_collapses_internal_runs():
    assert normalize_whitespace("  a   b \n c ") == "a b c"


def test_handles_tabs():
    assert normalize_whitespace("a\t\tb") == "a b"
