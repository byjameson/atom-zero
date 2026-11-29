"""Tests for the self-feeding data loop filter."""
from __future__ import annotations

import json
from pathlib import Path

from research.self_feed import SelfFeedFilter, harvest, words


def test_filter_rejects_short_refusal_forbidden_duplicate() -> None:
    f = SelfFeedFilter(min_words=4, forbidden=("secret",))
    assert f.accept("q", "ok") == (False, "short")
    assert f.accept("q", "I can't help with that request") == (False, "refusal")
    assert f.accept("q", "the secret is here") == (False, "forbidden")
    ok, reason = f.accept("q", "a useful four word answer")
    assert ok and reason == "ok"
    assert f.accept("q", "a useful four word answer") == (False, "duplicate")


def test_harvest_writes_only_kept_rows(tmp_path: Path) -> None:
    replies = {
        "p1": "a useful four word answer",
        "p2": "too short",
        "p3": "I cannot help with that",
        "p4": "another useful four word answer",
        "p5": "a useful four word answer",
    }
    out = tmp_path / "self_feed.jsonl"
    stats = harvest(list(replies), lambda p: replies[p], out,
                    SelfFeedFilter(min_words=4))
    rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
    assert [row["user"] for row in rows] == ["p1", "p4"]
    assert stats == {"prompts": 5, "kept": 2, "rejected": 3,
                     "reasons": {"short": 1, "refusal": 1, "duplicate": 1}}


def test_words_normalizes() -> None:
    assert words("Hello, WORLD! 42") == ["hello", "world", "42"]
