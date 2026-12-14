from slotplan.intervals import parse_interval, sort_by_start


def test_parse_interval_to_minutes():
    assert parse_interval("09:00-10:30") == (540, 630)


def test_sort_by_start_orders_intervals():
    assert sort_by_start([(90, 120), (30, 60)]) == [(30, 60), (90, 120)]
