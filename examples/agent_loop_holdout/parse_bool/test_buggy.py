import pytest

from buggy import parse_bool


def test_true_values():
    for value in ("true", "yes", "1"):
        assert parse_bool(value) is True


def test_false_values():
    for value in ("false", "no", "0"):
        assert parse_bool(value) is False


def test_invalid():
    with pytest.raises(ValueError):
        parse_bool("maybe")
