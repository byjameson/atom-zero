import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.feedback import FeedbackError, FeedbackStore


def test_non_utf8_feedback_file_is_a_feedback_error(tmp_path):
    path = tmp_path / "feedback.json"
    path.write_text("[]", encoding="utf-16")
    with pytest.raises(FeedbackError):
        FeedbackStore(path)


def test_valid_feedback_file_still_loads(tmp_path):
    store = FeedbackStore(tmp_path / "feedback.json")
    item = store.add("question", "answer")
    reloaded = FeedbackStore(tmp_path / "feedback.json")
    assert [row["id"] for row in reloaded.list()] == [item["id"]]
