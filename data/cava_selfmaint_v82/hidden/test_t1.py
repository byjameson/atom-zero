import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.conversation_memory import ConversationMemory


def _row(row_id, valid_from):
    return {
        "id": row_id,
        "key": "same",
        "value": "same value",
        "tags": "[]",
        "valid_from": valid_from,
    }


def test_hybrid_rerank_tie_breaks_equal_scores_by_valid_from_instant():
    rows = [
        _row("utc_middle", "2026-12-03T00:30:00Z"),
        _row("offset_earlier", "2026-12-03T01:00:00+02:00"),
        _row("fractional_later", "2026-12-03T00:45:00.500+00:00"),
    ]
    # Identical key/value/tags give equal hybrid scores. UTC instants:
    # offset_earlier 23:00Z < utc_middle 00:30Z < fractional_later 00:45:00.5Z.
    ranked = ConversationMemory._hybrid_rerank("anything", rows, 3)
    assert [row["id"] for row in ranked] == [
        "offset_earlier", "utc_middle", "fractional_later"]


def test_hybrid_rerank_maps_missing_and_invalid_valid_from_first():
    rows = [
        _row("utc_later", "2026-12-03T00:30:00Z"),
        {"id": "missing", "key": "same", "value": "same value",
         "tags": "[]"},
        _row("bad", "not-a-date"),
        _row("offset_earlier", "2026-12-03T01:00:00+02:00"),
    ]
    ranked = ConversationMemory._hybrid_rerank("anything", rows, 4)
    assert {row["id"] for row in ranked[:2]} == {"missing", "bad"}
    assert [row["id"] for row in ranked[2:]] == [
        "offset_earlier", "utc_later"]
