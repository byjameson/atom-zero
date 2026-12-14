from timekit.calendar import next_workday


def test_next_workday_skips_the_weekend():
    assert next_workday(4) == 0


def test_two_workdays_from_friday():
    assert next_workday(4, count=2) == 1


def test_next_workday_skips_holidays():
    assert next_workday(0, count=2, holidays=(2,)) == 3


def test_zero_count_returns_start():
    assert next_workday(0, count=0) == 0
