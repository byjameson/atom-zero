from slotplan.summary import busy_minutes


def test_busy_minutes_sums_durations():
    assert busy_minutes([(60, 90), (120, 150)]) == 60
