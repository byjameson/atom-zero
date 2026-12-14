from buggy import expand_run_length


def test_single_digit_runs():
    assert expand_run_length("a3b2c") == "aaabbc"


def test_multi_digit_run():
    assert expand_run_length("ab12") == "a" + "b" * 12


def test_missing_run_is_single_letter():
    assert expand_run_length("z") == "z"


def test_mixed_counts():
    assert expand_run_length("A2B10") == "AA" + "B" * 10
