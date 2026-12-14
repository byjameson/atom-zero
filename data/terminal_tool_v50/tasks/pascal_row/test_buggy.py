import pytest

from buggy import pascal_row


def test_row_zero():
    assert pascal_row(0) == [1]


def test_row_four():
    assert pascal_row(4) == [1, 4, 6, 4, 1]


def test_row_six():
    assert pascal_row(6) == [1, 6, 15, 20, 15, 6, 1]


def test_negative_row_rejected():
    with pytest.raises(ValueError):
        pascal_row(-1)
