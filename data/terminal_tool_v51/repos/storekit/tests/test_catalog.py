from storekit.catalog import available_skus, price_of


def test_prices_and_skus():
    assert price_of("coffee") == 799
    assert available_skus() == ["apple", "bread", "coffee", "milk"]
