"""Hidden tests for timeline.extract_timeline non-finite limit handling.

Defect: extract_timeline clamps limit with int(limit) inside try/except
(TypeError, ValueError). Non-finite floats such as float("inf") and
float("-inf") raise OverflowError from int(), escaping instead of using the
documented fallback limit of 100.
"""
from __future__ import annotations

from atomzero.timeline import extract_timeline


def _docs(count=1):
    class Docs:
        def chunks(self, limit):
            return [{
                "source": "history.txt",
                "title": "History",
                "page": None,
                "section": "",
                "chunk": f"Event number {index} happened on 5 January 2020.",
            } for index in range(count)]

    return Docs()


def test_positive_inf_limit_falls_back_to_100():
    result = extract_timeline(_docs(120), limit=float("inf"))
    assert result["limit"] == 100
    assert result["count"] == 120
    assert len(result["events"]) == 100


def test_negative_inf_limit_falls_back_to_100():
    result = extract_timeline(_docs(120), limit=float("-inf"))
    assert result["limit"] == 100
    assert result["count"] == 120
    assert len(result["events"]) == 100


def test_inf_limit_with_source_filter_falls_back_to_100():
    result = extract_timeline(
        _docs(3), source="history.txt", limit=float("inf"))
    assert result["limit"] == 100
    assert result["count"] == 3
    assert len(result["events"]) == 3
    assert result["source"] == "history.txt"


def test_control_valid_limits_are_clamped_unchanged():
    for value, expected_limit, expected_events in (
            (0, 1, 1), (2, 2, 2), (999, 500, 3)):
        result = extract_timeline(_docs(3), limit=value)
        assert result["limit"] == expected_limit
        assert result["count"] == 3
        assert len(result["events"]) == expected_events


def test_control_malformed_limits_fall_back_to_100():
    for value in ("bad", None, float("nan")):
        result = extract_timeline(_docs(3), limit=value)
        assert result["limit"] == 100
        assert result["count"] == 3


def test_control_events_and_provenance_unchanged():
    result = extract_timeline(_docs(2))
    assert result["limit"] == 100
    assert result["count"] == 2
    assert [event["date"] for event in result["events"]] == [
        "2020-01-05", "2020-01-05"]
    assert result["events"][0]["source"] == "history.txt"
    assert result["events"][0]["title"] == "History"
    assert result["events"][0]["precision"] == "day"
    assert result["events"][0]["text"].startswith("Event number 0")


def test_control_entity_filter_is_unchanged():
    result = extract_timeline(_docs(3), entity="number 2")
    assert result["limit"] == 100
    assert result["count"] == 1
    assert result["events"][0]["text"].startswith("Event number 2")
