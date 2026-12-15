import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.doc_memory import extractive_summary_units


def test_truncated_text_matches_sentences():
    units = [{
        "source": "a.txt", "page": 1, "section": "s",
        "text": "Alpha beta gamma. Delta epsilon zeta. Eta theta iota.",
    }]
    result = extractive_summary_units(
        units, max_sentences=3, max_chars=20)
    assert len(result["text"]) <= 20
    assert result["text"] == " ".join(
        sentence["text"] for sentence in result["sentences"])
    assert [sentence["text"]
            for sentence in result["sentences"]] == ["Alpha beta gamma."]
    assert result["citations"] == [
        {"source": "a.txt", "page": 1, "section": "s"}]


def test_first_sentence_truncated_without_mutating_input():
    units = [{
        "source": "b.txt", "page": 2, "section": "t",
        "text": "A very long single sentence that exceeds the limit.",
    }]
    result = extractive_summary_units(
        units, max_sentences=3, max_chars=10)
    assert result["text"] == "A very lon"
    assert len(result["sentences"]) == 1
    assert result["sentences"][0]["text"] == result["text"]
    assert result["citations"][0]["source"] == "b.txt"
    assert units[0]["text"].startswith("A very long single")


def test_multiple_sources_citations_trimmed():
    units = [
        {"source": "a.txt", "page": 1, "section": "",
         "text": "Alpha beta gamma."},
        {"source": "b.txt", "page": 2, "section": "",
         "text": "Delta epsilon zeta."},
    ]
    result = extractive_summary_units(
        units, max_sentences=3, max_chars=25)
    assert [sentence["text"]
            for sentence in result["sentences"]] == ["Alpha beta gamma."]
    assert [citation["source"]
            for citation in result["citations"]] == ["a.txt"]


def test_no_truncation_preserves_behavior():
    units = [{
        "source": "c.txt", "page": 3, "section": "u",
        "text": "Alpha beta gamma. Delta epsilon zeta. Eta theta iota.",
    }]
    result = extractive_summary_units(
        units, max_sentences=3, max_chars=2000)
    assert len(result["sentences"]) == 3
    assert result["text"] == " ".join(
        sentence["text"] for sentence in result["sentences"])
    assert result["citations"] == [
        {"source": "c.txt", "page": 3, "section": "u"}]
