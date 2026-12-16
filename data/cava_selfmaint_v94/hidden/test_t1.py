import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.recall_router import route_recall


def test_city_fact_stops_before_following_sentence():
    result = route_recall([
        "I live in Berlin. I like tea.",
        "What is my city?",
    ])
    assert result["handled"] is True
    assert result["kind"] == "city"
    assert result["value"] == "Berlin"
    assert result["answer"] == "Berlin."


def test_city_fact_stops_before_same_turn_question_and_extra_space():
    same_turn = route_recall("I live in Paris. What is my city?")
    assert same_turn["handled"] is True
    assert same_turn["value"] == "Paris"
    assert same_turn["answer"] == "Paris."

    spaced = route_recall([
        "I'm based in Lisbon.  I work remotely.",
        "Where am I based?",
    ])
    assert spaced["handled"] is True
    assert spaced["value"] == "Lisbon"
    assert spaced["answer"] == "Lisbon."


def test_other_recall_facts_and_plain_city_unchanged():
    izmir = route_recall(["I live in Izmir.", "Which city do I live in?"])
    assert izmir["answer"] == "Izmir."
    denizli = route_recall([
        "These days I am based in Denizli.", "Which city am I in?"])
    assert denizli["answer"] == "Denizli."
    name = route_recall(["My name is Ada.", "What is my name?"])
    assert name["answer"] == "Ada."
    plain = route_recall(["Hello! How are you today?"])
    assert plain["handled"] is False
