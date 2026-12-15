import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.doc_memory import extractive_summary


def test_truncated_summary_matches_sentences():
    chunks = ["Alpha beta gamma. Delta epsilon zeta. Eta theta iota."]
    result = extractive_summary(chunks, max_sentences=3, max_chars=20)
    assert len(result["text"]) <= 20
    assert result["text"] == " ".join(result["sentences"])
    assert result["sentences"] == ["Alpha beta gamma."]


def test_first_sentence_truncated():
    result = extractive_summary(
        ["A very long single sentence that exceeds the limit."],
        max_sentences=3, max_chars=10)
    assert result["text"] == "A very lon"
    assert result["sentences"] == ["A very lon"]


def test_more_sentences_than_limit():
    chunks = ["Alpha beta gamma. Delta epsilon zeta. "
              "Eta theta iota. Iota kappa lambda."]
    result = extractive_summary(chunks, max_sentences=2, max_chars=30)
    assert len(result["text"]) <= 30
    assert result["text"] == " ".join(result["sentences"])
    assert 1 <= len(result["sentences"]) <= 2


def test_no_truncation_preserves_behavior():
    chunks = ["Alpha beta gamma. Delta epsilon zeta."]
    result = extractive_summary(chunks, max_sentences=3, max_chars=2000)
    assert result["sentences"] == ["Alpha beta gamma.", "Delta epsilon zeta."]
    assert result["text"] == " ".join(result["sentences"])
