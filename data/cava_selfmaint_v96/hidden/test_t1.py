import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.briefing import build_briefing


def test_aware_datetime_generated_uses_host_local_wall_time():
    values = (
        datetime(2025, 12, 31, 23, 30,
                 tzinfo=timezone(timedelta(hours=-12))),
        datetime(2026, 1, 1, 11, 30, tzinfo=timezone.utc),
        datetime(2026, 1, 1, 14, 30,
                 tzinfo=timezone(timedelta(hours=3))),
    )
    expected = values[0].astimezone().strftime("%Y-%m-%d %H:%M")
    for value in values:
        assert value.astimezone().strftime("%Y-%m-%d %H:%M") == expected
        view = build_briefing(None, None, None, now=value)
        assert view["generated"] == expected


def test_naive_datetime_explicit_string_and_default_shape_unchanged():
    naive = build_briefing(
        None, None, None, now=datetime(2026, 3, 15, 9, 5))
    assert naive["generated"] == "2026-03-15 09:05"
    assert naive["text"].splitlines()[0] == "Daily brief - 2026-03-15 09:05"
    explicit = build_briefing(None, None, None, now="2026-03-15 09:05")
    assert explicit["generated"] == "2026-03-15 09:05"
    current = build_briefing(None, None, None)
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}",
                        current["generated"])
