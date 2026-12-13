from buggy import mask_email


def test_example():
    assert mask_email("alice@example.com") == "a***@example.com"


def test_short():
    assert mask_email("bob@test.io") == "b***@test.io"


def test_one_letter():
    assert mask_email("a@x.y") == "a***@x.y"
