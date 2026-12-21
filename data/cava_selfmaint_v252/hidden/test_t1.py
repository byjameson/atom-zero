"""Hidden tests for hungry.run_hungry string topics handling."""
from __future__ import annotations

import pytest

from atomzero.hungry import run_hungry


def _questions(topics):
    summary = run_hungry(None, None, dry_run=True, topics=topics)
    return [item["question"] for item in summary["results"]]


@pytest.mark.parametrize(("topics", "expected"), [
    ("Ankara", ["What is Ankara?"]),
    ("Ancient Rome", ["What is Ancient Rome?"]),
    ("Gpu", ["What is Gpu?"]),
    ("C++", ["What is C++?"]),
])
def test_single_string_topic_is_treated_as_one_topic(topics, expected):
    assert _questions(topics) == expected


def test_control_list_and_tuple_topics_still_work():
    assert _questions(["Ankara", "Izmir"]) == [
        "What is Ankara?", "What is Izmir?"]
    assert _questions(("Ankara", "Izmir")) == [
        "What is Ankara?", "What is Izmir?"]


def test_control_duplicate_topics_are_deduplicated():
    assert _questions(["Ankara", "Ankara"]) == ["What is Ankara?"]


def test_control_none_topics_has_no_candidates():
    summary = run_hungry(None, None, dry_run=True, topics=None)
    assert summary["results"] == []
    assert "no candidate questions" in summary["message"]


def test_control_budget_and_dry_run_summary_shape_unchanged():
    summary = run_hungry(
        None, None, teacher=None, dry_run=True, topics=["Ankara"],
        max_questions=2, max_provider_calls=0, min_confidence=0.55)
    assert summary["dry_run"] is True
    assert summary["provider_calls"] == 0
    assert summary["questions_attempted"] == 1
    assert summary["skipped"] == 1
    assert summary["results"][0]["status"] == "unknown"
    assert summary["weights_changed"] is False
