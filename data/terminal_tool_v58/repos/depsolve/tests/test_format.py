from depsolve.format import format_order


def test_format_order_joins_names():
    assert format_order(["a", "b", "c"]) == "a -> b -> c"
