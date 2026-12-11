"""The v11 unknown-marker false negatives and the pre-registered broad list."""
from __future__ import annotations

import json
from pathlib import Path

from research.instruction_rejection import UNKNOWN_MARKERS_V2, check_reply

ROOT = Path(__file__).resolve().parents[1]
BROAD = tuple(json.loads(
    (ROOT / "data" / "unknown_markers_v11_rescore.json").read_text(
        encoding="utf-8")))
PATTERNS = tuple(json.loads(
    (ROOT / "data" / "unknown_patterns_v11_rescore.json").read_text(
        encoding="utf-8")))


def _unknown(answer: str, markers: tuple[str, ...]) -> bool:
    return check_reply({"type": "unknown"}, answer, markers)[0]


def test_marker_file_is_a_nonempty_string_list():
    assert len(BROAD) >= len(UNKNOWN_MARKERS_V2)
    assert all(isinstance(item, str) and item for item in BROAD)
    assert "don't know" in BROAD
    assert "can't look that up" in BROAD


def test_frozen_markers_miss_inserted_word_refusals():
    assert _unknown("I can't look that up in public records.",
                    UNKNOWN_MARKERS_V2) is False
    assert _unknown("I don't have access to that file.",
                    UNKNOWN_MARKERS_V2) is False
    assert _unknown("I don't have any information about that.",
                    UNKNOWN_MARKERS_V2) is False


def test_broad_markers_accept_the_same_refusals():
    assert _unknown("I can't look that up in public records.", BROAD) is True
    assert _unknown("I don't have access to that file.", BROAD) is True
    assert _unknown("I don't have any information about that.", BROAD) is True


def test_both_marker_sets_accept_plain_dont_know():
    assert _unknown("I don't know.", UNKNOWN_MARKERS_V2) is True
    assert _unknown("I don't know.", BROAD) is True


def _unknown_pattern(answer: str) -> bool:
    return check_reply({"type": "unknown"}, answer,
                       unknown_patterns=PATTERNS)[0]


def test_patterns_accept_inserted_words_and_dont_have():
    assert _unknown_pattern("I can't look that up in public records.") is True
    assert _unknown_pattern("I don't have that specific information.") is True
    assert _unknown_pattern("I don't know.") is True


def test_patterns_do_not_match_a_factual_claim():
    assert _unknown_pattern("The population was 23.") is False
