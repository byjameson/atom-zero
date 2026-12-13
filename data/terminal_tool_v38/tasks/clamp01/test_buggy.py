from buggy import clamp01


def test_below_zero():
    assert clamp01(-0.5) == 0


def test_inside():
    assert clamp01(0.25) == 0.25


def test_above_one():
    assert clamp01(1.5) == 1
