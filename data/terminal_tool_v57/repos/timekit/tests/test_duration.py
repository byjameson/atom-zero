from timekit.duration import format_duration


def test_format_duration_with_hours_minutes_seconds():
    assert format_duration(3661) == "1h 1m 1s"
