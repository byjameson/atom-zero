import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.chat_human import ChatHuman


def test_fact_with_question_still_gets_an_answer(tmp_path):
    calls = []
    human = ChatHuman(tmp_path / "memory.json")

    def generator(text):
        calls.append(text)
        return "Paris is the capital."

    human.generator = generator
    reply = human.respond("My name is Ali, what is the capital of France?")
    assert calls == ["My name is Ali, what is the capital of France?"]
    assert reply == "Paris is the capital."


def test_plain_fact_is_still_remembered(tmp_path):
    human = ChatHuman(tmp_path / "memory.json")
    assert human.respond("My name is Ali.") == "I will remember that."
