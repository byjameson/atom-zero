import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.chat_human import extract_facts


def test_name_fact_stops_at_a_sentence_boundary():
    assert extract_facts("My name is Ali. I live in Paris.") == [
        ("name", "Ali"), ("location", "Paris")]


def test_name_fact_stops_before_a_lowercase_clause():
    assert extract_facts("my name is Ali and I like tea") == [
        ("name", "Ali"), ("likes", "tea")]


def test_multi_word_capitalized_name_is_kept():
    assert extract_facts("My name is Mary Jane Watson.") == [
        ("name", "Mary Jane Watson")]
