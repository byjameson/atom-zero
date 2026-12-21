"""Hidden tests for hf_chat REPL history cap."""
from __future__ import annotations

import pytest

import atomzero.hf_chat as hf_chat


class FakeBackend:
    def __init__(self, *args, **kwargs):
        self.calls = []
        self.max_new = 8

    def chat(self, messages, **kwargs):
        self.calls.append(([dict(message) for message in messages], kwargs))
        return "ok"


def _run_repl(monkeypatch, turns):
    fake = FakeBackend()
    monkeypatch.setattr(hf_chat, "HFBackend", lambda *a, **k: fake)
    prompts = iter([f"question {index}" for index in range(turns)] + ["exit"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(prompts))
    code = hf_chat.main([])
    return code, fake.calls


@pytest.mark.parametrize("turns", [7, 8, 9])
def test_repl_backend_history_never_exceeds_twelve_messages(monkeypatch, turns):
    code, calls = _run_repl(monkeypatch, turns)
    assert code == 0
    assert len(calls) == turns
    assert max(len(messages) for messages, _ in calls) <= 12


def test_repl_drops_oldest_pair_before_seventh_model_call(monkeypatch):
    code, calls = _run_repl(monkeypatch, 7)
    assert code == 0
    last_messages = calls[-1][0]
    assert len(last_messages) <= 12
    assert all(message["content"] != "question 0"
               for message in last_messages)
    assert last_messages[0]["role"] == "user"
    assert last_messages[-1]["content"] == "question 6"


def test_control_prompt_mode_uses_one_call(monkeypatch):
    fake = FakeBackend()
    monkeypatch.setattr(hf_chat, "HFBackend", lambda *a, **k: fake)
    code = hf_chat.main([
        "--prompt", "hello", "--temperature", "0.2", "--top-p", "0.9"])
    assert code == 0
    assert len(fake.calls) == 1
    messages, kwargs = fake.calls[0]
    assert messages == [{"role": "user", "content": "hello"}]
    assert kwargs == {"max_new": 8, "temperature": 0.2, "top_p": 0.9}


def test_control_short_repl_keeps_all_turns(monkeypatch):
    code, calls = _run_repl(monkeypatch, 3)
    assert code == 0
    assert [len(messages) for messages, _ in calls] == [1, 3, 5]
    last_messages = calls[-1][0]
    assert last_messages[0]["content"] == "question 0"
    assert last_messages[-1]["content"] == "question 2"
    assert [m["role"] for m in last_messages] == [
        "user", "assistant", "user", "assistant", "user"]


def test_control_exit_before_input_makes_no_call(monkeypatch):
    fake = FakeBackend()
    monkeypatch.setattr(hf_chat, "HFBackend", lambda *a, **k: fake)
    monkeypatch.setattr("builtins.input", lambda prompt="": "exit")
    assert hf_chat.main([]) == 0
    assert fake.calls == []


def test_control_eof_exits_cleanly(monkeypatch):
    fake = FakeBackend()
    monkeypatch.setattr(hf_chat, "HFBackend", lambda *a, **k: fake)

    def raise_eof(prompt=""):
        raise EOFError

    monkeypatch.setattr("builtins.input", raise_eof)
    assert hf_chat.main([]) == 0
    assert fake.calls == []
