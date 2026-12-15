import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.conversation_memory import ConversationMemory


class _Vector:
    def __init__(self, values):
        self.vals = list(values)

    def tolist(self):
        return list(self.vals)


class _Matrix:
    def __init__(self, rows):
        self.rows = [_Vector(row) for row in rows]

    def __getitem__(self, index):
        return self.rows[index]

    def __matmul__(self, other):
        return _Vector([
            sum(a * b for a, b in zip(row.vals, other.vals))
            for row in self.rows
        ])


class _EqualEmbedder:
    def embed(self, texts):
        return _Matrix([[1.0, 0.0] for _ in texts])


def _row(row_id, valid_from):
    return {
        "id": row_id,
        "key": "same",
        "value": "same value",
        "tags": "[]",
        "valid_from": valid_from,
    }


def test_neural_rerank_tie_breaks_equal_scores_by_valid_from_instant():
    rows = [
        _row("utc_middle", "2026-12-03T00:30:00Z"),
        _row("offset_earlier", "2026-12-03T01:00:00+02:00"),
        _row("fractional_later", "2026-12-03T00:45:00.500+00:00"),
    ]
    # UTC instants: offset_earlier 23:00Z < utc_middle 00:30Z
    # < fractional_later 00:45:00.5Z.
    ranked = ConversationMemory._neural_rerank(
        "anything", rows, 3, _EqualEmbedder())
    assert [row["id"] for row in ranked] == [
        "offset_earlier", "utc_middle", "fractional_later"]


def test_neural_rerank_maps_missing_and_invalid_valid_from_first():
    rows = [
        _row("utc_later", "2026-12-03T00:30:00Z"),
        {"id": "missing", "key": "same", "value": "same value",
         "tags": "[]"},
        _row("bad", "not-a-date"),
        _row("offset_earlier", "2026-12-03T01:00:00+02:00"),
    ]
    ranked = ConversationMemory._neural_rerank(
        "anything", rows, 4, _EqualEmbedder())
    assert {row["id"] for row in ranked[:2]} == {"missing", "bad"}
    assert [row["id"] for row in ranked[2:]] == [
        "offset_earlier", "utc_later"]
