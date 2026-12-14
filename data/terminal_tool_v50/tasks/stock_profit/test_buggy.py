from buggy import stock_profit


def test_classic_dip():
    assert stock_profit([7, 1, 5, 3, 6, 4]) == 5


def test_falling_market():
    assert stock_profit([7, 6, 4, 3, 1]) == 0


def test_rising_market():
    assert stock_profit([1, 2, 3, 4, 5]) == 4


def test_sell_before_buy_is_ignored():
    assert stock_profit([2, 4, 1]) == 2


def test_monotone_fall():
    assert stock_profit([5, 4, 3, 2, 1]) == 0


def test_empty_prices():
    assert stock_profit([]) == 0
