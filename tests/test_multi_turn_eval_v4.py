from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "data/multi_turn_v4/eval_1000.jsonl"


def test_eval_1000_shape():
    if not EVAL.is_file():
        pytest.skip("private 1,000-row eval data is not present")
    rows = [json.loads(line) for line in EVAL.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 1000
    counts = Counter(row["category"] for row in rows)
    assert len(counts) == 10
    assert set(counts.values()) == {100}
    ids = [row["id"] for row in rows]
    assert len(set(ids)) == 1000
    for row in rows:
        assert [message["role"] for message in row["messages"]] == [
            "user", "assistant", "user"]
        assert all(message["content"].strip() for message in row["messages"])
