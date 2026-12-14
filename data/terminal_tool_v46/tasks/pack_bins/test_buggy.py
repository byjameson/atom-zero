import pytest

from buggy import pack_bins


def test_exact_fit():
    assert pack_bins([4, 4, 4], 8) == [[4, 4], [4]]


def test_first_fit_reuse():
    assert pack_bins([3, 5, 2, 6], 8) == [[3, 5], [2, 6]]


def test_multiple_bins():
    assert pack_bins([1, 2, 3, 4], 5) == [[1, 2], [3], [4]]


def test_empty_items():
    assert pack_bins([], 5) == []


def test_item_too_large():
    with pytest.raises(ValueError):
        pack_bins([9], 5)


def test_two_full_bins():
    assert pack_bins([5, 5], 5) == [[5], [5]]
