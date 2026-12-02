from buggy import roman_to_int


def test_simple():
    assert roman_to_int("XII") == 12
    assert roman_to_int("MCMXCIV") == 1994


def test_subtractive():
    assert roman_to_int("IV") == 4
    assert roman_to_int("IX") == 9
