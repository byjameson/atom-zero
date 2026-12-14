import pytest

from csvtool.aggregate import sum_column


def test_total_of_positive_amounts():
    lines = ["name,amount", "a,$10", "b,32"]
    assert sum_column(lines, "amount") == 42


def test_total_handles_parenthesized_credits():
    lines = ["name,amount", "a,100", "b,(250)", "c,50"]
    assert sum_column(lines, "amount") == -100


def test_negative_amounts_reduce_the_total():
    lines = ["item,amount", "a,(40)", "b,10"]
    assert sum_column(lines, "amount") == -30


def test_missing_column_raises_keyerror():
    lines = ["name,amount", "a,10"]
    with pytest.raises(KeyError):
        sum_column(lines, "total")
