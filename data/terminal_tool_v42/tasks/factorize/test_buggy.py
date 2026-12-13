from buggy import factorize


def test_composite():
    assert factorize(12) == [2, 2, 3]


def test_prime():
    assert factorize(13) == [13]


def test_one():
    assert factorize(1) == []
