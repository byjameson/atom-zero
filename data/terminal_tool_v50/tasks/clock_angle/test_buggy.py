import pytest

from buggy import clock_angle


def test_three_oclock():
    assert clock_angle(3, 0) == 90


def test_half_past_twelve():
    assert clock_angle(12, 30) == 165


def test_six_oclock():
    assert clock_angle(6, 0) == 180


def test_quarter_to_one():
    assert clock_angle(0, 45) == 112.5


def test_last_minute():
    assert clock_angle(23, 59) == 5.5


def test_bad_minute_rejected():
    with pytest.raises(ValueError):
        clock_angle(9, 60)
