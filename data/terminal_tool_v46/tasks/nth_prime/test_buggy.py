import pytest

from buggy import nth_prime


def test_first_prime():
    assert nth_prime(1) == 2


def test_fifth_prime():
    assert nth_prime(5) == 11


def test_tenth_prime():
    assert nth_prime(10) == 29


def test_hundredth_prime():
    assert nth_prime(100) == 541


def test_zero_rejected():
    with pytest.raises(ValueError):
        nth_prime(0)


def test_second_prime():
    assert nth_prime(2) == 3
