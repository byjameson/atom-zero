import pytest

from buggy import min_coins


def test_standard_change():
    assert min_coins([1, 2, 5], 11) == 3


def test_impossible_amount():
    assert min_coins([2], 3) == -1


def test_zero_amount():
    assert min_coins([1], 0) == 0


def test_no_combination():
    assert min_coins([5, 7], 11) == -1


def test_three_coins():
    assert min_coins([2, 3, 7], 12) == 3


def test_no_coin_types():
    assert min_coins([], 5) == -1


def test_negative_amount():
    with pytest.raises(ValueError):
        min_coins([1], -1)
