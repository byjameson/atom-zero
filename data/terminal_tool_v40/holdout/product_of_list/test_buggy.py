from buggy import product_of_list


def test_product():
    assert product_of_list([2, 3, 4]) == 24


def test_single():
    assert product_of_list([5]) == 5


def test_empty():
    assert product_of_list([]) == 1
