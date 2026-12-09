"""500-task scale-set construction checks (no model load)."""
from __future__ import annotations

from research.scale_eval import doc_tasks, math_tasks


def test_math_set_is_260_unique_integer_tasks() -> None:
    rows = math_tasks()
    assert len(rows) == 260
    assert len({row["id"] for row in rows}) == 260
    for row in rows:
        assert row["domain"] == "math"
        assert int(row["expected"]) == int(row["expected"])
        assert row["passed"] is True


def test_document_set_is_the_authored_100() -> None:
    rows = doc_tasks()
    assert len(rows) == 100
    assert all(row["domain"] == "document" for row in rows)
    assert all(row["passed"] for row in rows)
