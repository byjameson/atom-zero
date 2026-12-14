import pytest

from buggy import gray_code


def test_zero_bits():
    assert gray_code(0) == [0]


def test_two_bits():
    assert gray_code(2) == [0, 1, 3, 2]


def test_three_bits():
    assert gray_code(3) == [0, 1, 3, 2, 6, 7, 5, 4]


def test_negative_width_rejected():
    with pytest.raises(ValueError):
        gray_code(-1)


def test_five_bit_length():
    assert len(gray_code(5)) == 32
