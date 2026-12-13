from buggy import bool_to_int


def test_true():
    assert bool_to_int(True) is 1


def test_false():
    assert bool_to_int(False) is 0


def test_truthy():
    assert bool_to_int(1) == 1
