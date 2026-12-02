from buggy import parse_duration


def test_hours_and_minutes():
    assert parse_duration("1h 30m") == 90


def test_minutes_only():
    assert parse_duration("45m") == 45
