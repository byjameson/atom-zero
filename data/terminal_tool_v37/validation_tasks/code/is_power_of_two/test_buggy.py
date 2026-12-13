from buggy import is_power_of_two


def test_one():
    assert is_power_of_two(1) is True


def test_power():
    assert is_power_of_two(16) is True


def test_not_power():
    assert is_power_of_two(18) is False


def test_zero():
    assert is_power_of_two(0) is False
