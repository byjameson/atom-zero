import pytest

from buggy import base_convert


def test_hex():
    assert base_convert(255, 16) == "FF"


def test_negative_binary():
    assert base_convert(-10, 2) == "-1010"


def test_zero():
    assert base_convert(0, 8) == "0"


def test_small_binary():
    assert base_convert(5, 2) == "101"


def test_hex_large():
    assert base_convert(1000, 16) == "3E8"


def test_bad_base():
    with pytest.raises(ValueError):
        base_convert(7, 1)
